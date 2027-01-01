require 'stringio'
require 'rbconfig'
load File.expand_path('../bin/ai-dev-sandbox',__dir__)
S = Sandbox
$count = 0
def check(value)
  raise "Failed assertion #{$count+1}" unless value
  $count += 1
end
def blocked
  yield
  check(false)
rescue Sandbox::Blocked
  check(true)
end
def cli(*args)
  output,_,status = Open3.capture3(RbConfig.ruby,'--disable-gems','bin/ai-dev-sandbox',*args)
  [status.exitstatus,output]
end
check(cli('--version')==[0,"0.1.0\n"])
blocked { S.validate('unknown'=>1) }
blocked { S.validate('local'=>'../bad') }
blocked { S.validate('local'=>'test','gateway'=>11434) }
blocked { S.validate('output'=>9000,'local'=>'test') }
%w[nvidia openrouter].each do |p|
  %w[free zero].each { |b| blocked { S.validate('provider'=>p,'budget'=>b,'model'=>'example') } }
  cfg = S.validate('provider'=>p,'budget'=>'paid','model'=>'example','fallback'=>true,'local'=>'fixture')
  routes = S.routes(cfg)
  check(routes['model_list'].size==2)
  check(routes['model_list'][0]['litellm_params']['api_key'].start_with?('os.environ/'))
end
mock = Object.new.extend(Sandbox)
def mock.http(_,path,key=nil,payload=nil)
  return [200,'{"models":[{"name":"toy"}]}'] if path=='/api/tags'
  return [403,''] unless key=='fixture'
  return [200,'{"choices":[{"message":{"content":"OK"}}]}'] if payload
  [200,'{"data":[{"id":"primary"}]}']
end
mock.verify(S.validate('local'=>'toy'),'fixture',true)
blocked { mock.verify(S.validate('local'=>'toy'),'bad') }
blocked { mock.verify(S.validate('local'=>'missing'),'fixture') }
require_relative 'models'
check(S.validate(JSON.parse(File.read('configs/config.example.json')))['security']=='strict')
if S.platform!='Windows'
  Dir.mktmpdir('fixture-',Dir.pwd) do |d|
    root,work,file = %w[state work input.json].map { |n| File.join(d,n) }
    if %w[macOS Linux].include?(S.platform)
      src = File.join(d,'fixture')
      File.binwrite(src,[S.platform=='macOS' ? 'cffaedfe' : '7f454c46'].pack('H*')+'synthetic')
      args = ['vendor','ollama',src,Digest::SHA256.file(src).hexdigest,d,'--confirm']
      check(cli(*args).first==0)
      check(cli(*args).first!=0)
      check(cli('vendor','claude',src,'0'*64,d,'--confirm').first==2)
      check(!File.exist?(File.join(d,'claude')) && Dir.children(d).grep(/^\.vendor-/).empty?)
    end
    c = S.validate('root'=>root,'workspace'=>work,'agent'=>'codex','paths'=>{'codex'=>RbConfig.ruby})
    File.write(file,JSON.generate(c))
    check(cli('install','--config',file).first==2)
    check(!File.exist?(root))
    c['security']='standard'
    File.write(file,JSON.generate(c))
    run = lambda do |*args|
      code,out = cli(*args)
      raise out unless code==0
      check(!out.include?(d))
    end
    answers = [root,work].insert(1,'no')+['no','standard','codex',RbConfig.ruby]+['']*6
    _,_,wizard = Open3.capture3(RbConfig.ruby,'--disable-gems','bin/ai-dev-sandbox','install','--dry-run',stdin_data:answers.join("\n")+"\n")
    check(wizard.success?)
    run.call('install','--config',file,'--dry-run')
    check(!File.exist?(root))
    run.call('install','--config',file)
    ids = S.active(root)
    run.call('install','--config',file)
    check(S.active(root)==ids)
    run.call('doctor','--root',root)
    File.write(File.join(work,'AGENTS.md'),'existing')
    run.call('context','--root',root)
    check(File.read(File.join(work,'AGENTS.md'))=='existing')
    expected = %w[AGENTS.md ARCHITECTURE.md CLAUDE.md DECISIONS.md PROJECT_STATUS.md TASKS.md]
    check(Dir.children(work).sort==expected.sort)
    (expected-['AGENTS.md']).each do |name|
      text = File.read(File.join(work,name))
      check(text.include?(c['name']) && !text.include?('{{project}}'))
    end
    check(File.read(File.join(work,'PROJECT_STATUS.md')).include?('## Next'))
    File.write(file,JSON.generate(c.merge('context'=>8192)))
    check(cli('install','--config',file).first==2)
    run.call('configure','--config',file)
    run.call('rollback','--root',root)
    check(S.active(root).first==ids.first)
    run.call('repair','--root',root)
    check(cli('uninstall','--root',root,'--confirm','--dry-run').first==2)
    run.call('uninstall','--root',root,'--confirm')
    check(File.directory?(work) && File.directory?(root+'.archive'))
    File.symlink(work,root)
    blocked { S.secure_path(root) }
    File.unlink(root)
    begin
      S.commit(c)
      check(false)
    rescue Errno::EEXIST
      check(!File.exist?(root) && File.directory?(work))
    end
  end
end

# Parse the actual policies. Only the fixed, reviewed guard below runs locally.
require 'yaml'
bootstrap = nil
approval = "vars.HOSTED_EXECUTION_APPROVED == 'true' && fromJSON(vars.HOSTED_EXECUTION_APPROVED || 'false')"
entry = [approval, 'inputs.privacy_reviewed', "github.ref_type == 'branch'",
         "github.ref == format('refs/heads/{0}', github.event.repository.default_branch)",
         'vars.PRIVACY_REVIEWED_SHA == github.sha', 'vars.VERIFIED_BOOTSTRAP_SHA == github.sha',
         "contains(fromJSON(vars.VERIFIED_RUNNERS || '[]'), 'ubuntu-24.04')"].join(' && ')
guard = <<~'BASH'
  test "$APPROVAL" = true
  test "$GITHUB_REF_TYPE" = branch
  test -n "$DEFAULT_BRANCH"
  test "$GITHUB_REF" = "refs/heads/$DEFAULT_BRANCH"
BASH
expected_jobs = {'check.yml'=>%w[source native enforcement], 'pages.yml'=>%w[preview]}
check(Dir['.github/workflows/*.{yml,yaml}'].map { |p| File.basename(p) }.sort == expected_jobs.keys.sort)
expected_jobs.each do |filename, names|
  workflow = YAML.safe_load(File.read(".github/workflows/#{filename}"), aliases: true)
  # YAML 1.1 parsers may read the unquoted on key as true.
  triggers = workflow['on'] || workflow.fetch(true)
  check(triggers.keys == ['workflow_dispatch'])
  inputs = triggers.fetch('workflow_dispatch').fetch('inputs')
  check(inputs.key?('privacy_reviewed') && inputs.values.all? { |i| i['type']=='boolean' && i['default']==false })
  check(workflow['permissions'] == {})
  check(workflow['concurrency'] == {'group'=>'ai-dev-sandbox-hosted','cancel-in-progress'=>true})
  jobs = workflow.fetch('jobs')
  check(jobs.keys.sort == names.sort)
  jobs.each do |name, job|
    check(job['permissions'] == {'contents'=>'read'} && !job.key?('environment'))
    steps = job.fetch('steps')
    # Static shells only, including inherited job defaults and YAML aliases.
    shells = [workflow.dig('defaults', 'run', 'shell'), job.dig('defaults', 'run', 'shell')]
    check((shells + steps.map { |s| s['shell'] }).compact.all? { |s| %w[bash pwsh].include?(s) })
    actions = steps.select { |step| step.key?('uses') }
    check(actions.empty?)
    step = steps.fetch(%w[source preview].include?(name) ? 1 : 0)
    bootstrap ||= step
    check(step == bootstrap && step['name']=='Verify anonymous Git checkout')
    check(step.fetch('env') == {'APPROVAL'=>'${{ vars.HOSTED_EXECUTION_APPROVED }}',
                                'DEFAULT_BRANCH'=>'${{ github.event.repository.default_branch }}',
                                'REVIEWED'=>'${{ vars.PRIVACY_REVIEWED_SHA }}',
                                'BOOTSTRAP'=>'${{ vars.VERIFIED_BOOTSTRAP_SHA }}'})
    commands = steps.map { |step| step['run'] }.compact.join("\n")
    check(!commands.match?(/\b(?:git\s+push|gh\s+(?:release|api)|twine\s+upload|npm\s+publish|gh-pages|deploy-pages)\b/i))
    case name
    when 'source','preview'
      check(job['if'] == entry)
      check(steps.first['shell']=='bash' && steps.first['run']==guard)
      check(steps.first['env']=={'APPROVAL'=>'${{ vars.HOSTED_EXECUTION_APPROVED }}',
                                 'DEFAULT_BRANCH'=>'${{ github.event.repository.default_branch }}'})
    when 'native'
      check(job['needs']=='source' && job['if']=="needs.source.outputs.native_ready == 'true' && #{approval}")
      check(job.dig('strategy','max-parallel') == 1)
    when 'enforcement'
      check(job['needs']=='source' && job['if']=="#{approval} && inputs.enforcement")
    end
  end
end
unless S.platform == 'Windows'
  valid = {'DEFAULT_BRANCH'=>'main','GITHUB_REF_TYPE'=>'branch','GITHUB_REF'=>'refs/heads/main','APPROVAL'=>'true'}
  accepted = lambda do |env|
    _,_,status = Open3.capture3(env, '/bin/bash', '--noprofile', '--norc', '-eo', 'pipefail',
                               '-c', guard, unsetenv_others: true)
    status.success?
  end
  check(accepted.call(valid))
  [nil, '', 'false', 'True', 'TRUE', '1', 'yes', ' true', 'true ', '"true"', 'null'].each do |value|
    check(!accepted.call(valid.merge('APPROVAL'=>value)))
  end
  [{'GITHUB_REF_TYPE'=>'tag'}, {'GITHUB_REF'=>'refs/tags/main'}, {'GITHUB_REF'=>'refs/heads/Main'},
   {'GITHUB_REF'=>'refs/heads/other'}, {'DEFAULT_BRANCH'=>''}].each do |change|
    check(!accepted.call(valid.merge(change)))
  end
end
puts "#{$count} assertions passed"
