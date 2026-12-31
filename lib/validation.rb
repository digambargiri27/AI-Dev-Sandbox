module Sandbox
  def local_suite(c,key)
    require_ok(c['provider']=='local' && c['agent']!='codex','Only a local gateway can run model tests')
    require_ok(c['output']>=64 && c['context']>=512,'Use at least 512 context and 64 output tokens')
    verify(c,key,true)
    request = lambda do |body|
      payload = {'model'=>'primary','max_tokens'=>64}.merge(body)
      status,response = http(c['gateway'],'/v1/chat/completions',key,payload)
      require_ok(status==200,'Local completion request failed')
      response
    end
    prompt = [{'role'=>'user','content'=>'Respond with the number 7 only.'}]
    stream = request.call('messages'=>prompt,'stream'=>true)
    chunks = stream.lines.grep(/^data:/).map { |l| l.sub(/^data:\s*/,'').strip }
    require_ok(chunks.pop=='[DONE]' && chunks.map { |line| JSON.parse(line).dig('choices',0,'delta','content') }.join.include?('7'),'Unexpected event stream')
    event('stream','PASS','content and end marker')
    msg = [{'role'=>'user','content'=>'Call fixture_value with no arguments. Return its result exactly.'}]
    schema = {'type'=>'function','function'=>{'name'=>'fixture_value','description'=>'Returns a synthetic value','parameters'=>{'type'=>'object','properties'=>{}}}}
    first = JSON.parse(request.call('messages'=>msg,'tools'=>[schema]))
    assistant = first.dig('choices',0,'message')
    calls = assistant.fetch('tool_calls')
    require_ok(calls.size==1 && calls.first.dig('function','name')=='fixture_value' &&
               JSON.parse(calls.first.dig('function','arguments'))=={},'No valid synthetic function call')
    id = calls.first.fetch('id')
    require_ok(id.is_a?(String) && !id.empty?,'Tool call missing identifier')
    value = SecureRandom.hex(4)
    result = {'role'=>'tool','tool_call_id'=>id,'content'=>value}
    second = JSON.parse(request.call('messages'=>msg+[assistant,result],'tools'=>[schema]))
    require_ok(second.dig('choices',0,'message','content').to_s.include?(value),'Tool result missing')
    event('tool round trip','PASS','synthetic result echoed')
    limit = JSON.parse(request.call('messages'=>prompt,'max_tokens'=>1)).dig('usage','completion_tokens')
    require_ok(limit.is_a?(Integer) && limit.between?(0,1),'Completion token usage absent or above request')
    event('output limit','PASS','reported at most one token')
    event('context boundary and failover','SKIPPED','needs model-specific tokenizer and controlled outage')
  end
end
