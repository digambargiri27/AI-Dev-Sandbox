class FakeGateway
  include Sandbox
  attr_accessor :broken

  def http(_,path,key=nil,payload=nil)
    return [200,'{"models":[{"name":"toy"}]}'] if path=='/api/tags'
    return [401,''] unless key=='fixture'
    return [200,'{"data":[{"id":"primary"}]}'] unless payload
    if payload['stream']
      return [200,''] if broken
      return [200,%Q{data: {"choices":[{"delta":{"content":"7"}}]}\n\ndata: [DONE]\n}]
    end
    last = payload['messages'].last
    msg = {'content'=>last['role']=='tool' ? last['content'] : '7'}
    if payload['tools'] && last['role']=='user'
      msg['tool_calls'] = [{'id'=>'one','function'=>{'name'=>'fixture_value','arguments'=>'{}'}}]
    end
    [200,JSON.generate(choices:[{message:msg}],usage:{completion_tokens:1})]
  end
end

fake = FakeGateway.new
local = S.validate('local'=>'toy')
fake.local_suite(local,'fixture')
fake.broken = true
blocked { fake.local_suite(local,'fixture') }
blocked { fake.local_suite(local.merge('provider'=>'openrouter'),'fixture') }
check(!JSON.generate(S.routes(local)).include?('api_key'))
