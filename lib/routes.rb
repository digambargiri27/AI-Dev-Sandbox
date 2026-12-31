module Sandbox
  PROVIDERS = {'local'=>['ollama_chat',nil], 'openrouter'=>['openrouter','OPENROUTER_API_KEY'],
               'nvidia'=>['nvidia_nim','NVIDIA_API_KEY']}.freeze

  def routes(c)
    entries = []
    add = lambda do |provider,name|
      prefix,key = PROVIDERS.fetch(provider)
      params = {'model'=>"#{prefix}/#{name}", 'max_tokens'=>c['output']}
      if key
        params['api_key'] = "os.environ/#{key}"
      else
        params['api_base'] = "http://127.0.0.1:#{c['ollama']}"
        params['num_ctx'] = c['context']
      end
      entries << {'model_name'=>entries.empty? ? 'primary' : 'reserve', 'litellm_params'=>params}
    end
    add.call(c['provider'], c['provider']=='local' ? c['local'] : c['model'])
    add.call('local',c['local']) if c['fallback']
    config = {'model_list'=>entries,'general_settings'=>{'master_key'=>'os.environ/LITELLM_MASTER_KEY'}}
    config['litellm_settings'] = {'fallbacks'=>[{'primary'=>['reserve']}]} if c['fallback']
    config
  end

  def http(port,path,key=nil,payload=nil)
    client = Net::HTTP.new('127.0.0.1',port,nil)
    client.open_timeout = 2
    client.read_timeout = payload ? 45 : 4
    client.max_retries = 0
    req = payload ? Net::HTTP::Post.new(path) : Net::HTTP::Get.new(path)
    req['Authorization'] = "Bearer #{key}" if key
    if payload
      req['Content-Type'] = 'application/json'
      req.body = JSON.generate(payload)
    end
    body = +''
    code = client.start do |conn|
      conn.request(req) do |r|
        r.read_body do |chunk|
          require_ok(body.bytesize + chunk.bytesize <= 1048576,'Response oversized')
          body << chunk
        end
      end.code.to_i
    end
    [code,body]
  end

  def inventory(c)
    code,body = http(c['ollama'],'/api/tags')
    require_ok(code==200,'Check local Ollama endpoint')
    JSON.parse(body).fetch('models').map { |m| m.fetch('name') }.grep(/\A[\w.:\/-]{1,150}\z/)
  end

  def verify(c,key,infer=false)
    return event('Codex login','SKIPPED','verify in official CLI') if c['agent']=='codex'
    if c['provider']=='local' || c['fallback']
      require_ok(inventory(c).include?(c['local']),'Start Ollama and install the exact model tag')
      event('local inventory','PASS','selected tag present')
    end
    port = c['gateway']
    [nil,SecureRandom.hex(16)].each do |bad|
      status,_ = http(port,'/v1/models',bad)
      require_ok([401,403].include?(status),'Gateway failed negative authentication control')
    end
    code,body = http(port,'/v1/models',key)
    require_ok(code==200 && JSON.parse(body).fetch('data').any? { |m| m['id']=='primary' },'Gateway authentication or model discovery failed')
    event('gateway authentication','PASS','missing and invalid denied, primary visible')
    return unless infer
    require_ok(c['provider']=='local','External inference validation disabled')
    code,body = http(port,'/v1/chat/completions',key,{'model'=>'primary','messages'=>[{'role'=>'user','content'=>'Reply OK'}],'max_tokens'=>[8,c['output']].min})
    require_ok(code==200 && !JSON.parse(body).dig('choices',0,'message','content').to_s.empty?,'No local completion')
    event('local completion','PASS','nonempty response')
  end

  def secret(label)
    require_ok(STDIN.tty?, 'Use a trusted terminal')
    print "Enter #{label} (hidden) "
    value = STDIN.noecho { STDIN.gets }.to_s.strip
    puts
    require_ok(value.match?(/\A[!-~]{12,512}\z/),'Missing or malformed credential')
    value
  end

  def launch(c,action,dir)
    workspace = c['workspace']
    secure_path(workspace)
    require_ok(File.owned?(workspace) && File.directory?(workspace),'Workspace changed')
    env = {'HOME'=>Dir.home,'PATH'=>ENV.fetch('PATH'),'TERM'=>'xterm-256color'}
    flags = {unsetenv_others:true, chdir:workspace}
    port = c['gateway'].to_s
    case action
    when 'codex','login'
      tool = 'codex'
      args = action=='login' ? ['login'] : ['--sandbox','workspace-write','--ask-for-approval','never']
    when 'claude'
      tool = 'claude'
      client_key = secret('limited gateway client key')
      verify(c,client_key)
      env.merge!('ANTHROPIC_BASE_URL'=>"http://127.0.0.1:#{port}",'ANTHROPIC_AUTH_TOKEN'=>client_key,
                 'CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC'=>'1')
      args = ['--model','primary']
    when 'serve'
      tool = 'litellm'
      TCPServer.open('127.0.0.1',c['gateway']) { |s| s.close }
      env['LITELLM_MASTER_KEY'] = secret('gateway master key')
      key = PROVIDERS.fetch(c['provider'])[1]
      env[key] = secret(key) if key
      args = ['--config',File.join(dir,'gateway.yaml'),'--host','127.0.0.1','--port',port]
      flags.merge!(chdir:dir,out:File::NULL,err:File::NULL)
    when 'pull'
      require_ok(c['download'] && !c['local'].empty? && ask('Confirm large download by typing model ID')==c['local'],'Download cancelled')
      tool = 'ollama'
      env['OLLAMA_HOST'] = "http://127.0.0.1:#{c['ollama']}"
      args = ['pull',c['local']]
    end
    require_ok(tool=='ollama' || needed(c).include?(tool),'Component not selected')
    path = binary(c,tool)
    require_ok(path && File.executable?(path),'Missing executable')
    exec(env,[path,tool],*args,flags)
  end
end
