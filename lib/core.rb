require 'json'
require 'fileutils'
require 'tmpdir'
require 'net/http'
require 'openssl'
require 'open3'
require 'digest'
require 'securerandom'
require 'io/console'

module Sandbox
  extend self
  VERSION = '0.1.0'
  class Blocked < StandardError; end

  def require_ok(condition, message)
    raise Blocked, message unless condition
  end

  def event(check, result, actual, expected = 'available', fix = 'none')
    puts JSON.generate(check: check, result: result, actual: actual, expected: expected,
                       platform: platform, version: VERSION, remediation: fix)
  end

  def platform
    case RUBY_PLATFORM
    when /darwin/ then 'macOS'
    when /linux/ then ENV.key?('WSL_INTEROP') || ENV.key?('WSL_DISTRO_NAME') ? 'WSL2 candidate' : 'Linux'
    when /mingw|mswin/ then 'Windows'
    else 'unknown'
    end
  end

  def defaults
    {'name'=>'AI-Dev-Sandbox', 'root'=>File.expand_path('~/.ai-dev-sandbox'),
     'workspace'=>File.expand_path('~/projects/demo'), 'reuse'=>false,
     'security'=>'strict', 'agent'=>'gateway', 'provider'=>'local',
     'model'=>'', 'local'=>'', 'fallback'=>false, 'budget'=>'zero',
     'gateway'=>4100, 'ollama'=>11434, 'context'=>4096, 'output'=>512,
     'paths'=>{}, 'account'=>false, 'download'=>false}
  end

  def tools
    %w[codex claude litellm ollama python3 node npm]
  end

  def validate(raw)
    base = defaults
    require_ok(raw.is_a?(Hash) && (raw.keys - base.keys).empty?, 'Unknown configuration fields')
    c = base.merge(raw)
    base.each do |k,v|
      require_ok(v == false ? [true,false].include?(c[k]) : c[k].is_a?(v.class), "Invalid type for #{k}")
    end
    %w[root workspace].each do |key|
      p = c[key]
      require_ok(!p.match?(/[[:cntrl:]]/) && File.expand_path(p) == p && File.dirname(p) != p, "Use a normalized absolute #{key} path")
    end
    a,b = c.values_at('root','workspace').map { |p| p.downcase + '/' }
    require_ok(!a.start_with?(b) && !b.start_with?(a), 'Choose separate state and workspace directories')
    require_ok(c['name'].match?(/\A[\w .-]{1,50}\z/), 'Invalid project name')
    require_ok(%w[strict standard].include?(c['security']), 'Invalid security profile')
    require_ok(%w[codex claude both gateway].include?(c['agent']), 'Invalid agent')
    require_ok(%w[zero free paid].include?(c['budget']), 'Invalid budget')
    require_ok(PROVIDERS.key?(c['provider']), 'Unknown provider')
    require_ok(c['gateway'] != c['ollama'] && %w[gateway ollama].all? { |k| (1024..65535).cover?(c[k]) }, 'Choose distinct unprivileged ports')
    require_ok(c['output'].between?(1, c['context']-1) && c['context'] <= 1048576, 'Check token limits')
    require_ok((c['paths'].keys - tools).empty? && c['paths'].values.all? { |p| p.is_a?(String) && File.expand_path(p) == p }, 'Use absolute executable paths')
    if c['agent'] != 'codex'
      cloud = c['provider'] != 'local'
      require_ok(!c['download'] || !cloud || c['fallback'],'Download requires a local route')
      require_ok(!cloud || c['budget'] == 'paid', 'Cloud price cannot be guaranteed. Choose local or explicitly approve paid usage')
      require_ok(cloud || !c['fallback'], 'Fallback requires a cloud primary')
      keys = cloud ? ['model'] : ['local']
      keys << 'local' if c['fallback']
      keys.each do |k|
        require_ok(c[k].match?(/\A[a-zA-Z0-9][\w.:\/-]{0,149}\z/) && !c[k].include?('..'), "Specify a valid #{k} model identifier")
      end
    else
      require_ok(c['provider']=='local' && !c['fallback'] && !c['download'], 'Codex uses official login only')
    end
    c
  end

  def ask(label, default = '')
    print "#{label} [#{default}] "
    line = STDIN.gets
    require_ok(line, 'Setup cancelled')
    line.strip.empty? ? default : line.strip
  end

  def wizard
    c = defaults
    c['root'] = File.expand_path(ask('Private installation directory', c['root']))
    c['reuse'] = ask('Reuse existing project? yes/no','no') == 'yes'
    c['workspace'] = File.expand_path(ask('Project path including folder name',c['workspace']))
    c['account'] = ask('Require dedicated account creation? (manual only)','no') == 'yes'
    c['security'] = ask('strict blocks unsupported isolation. standard provides NO containment','strict')
    c['agent'] = ask('codex (subscription), claude, both or gateway','gateway')
    puts 'Reuse trusted installations via PATH or enter absolute paths including isolated environment binaries.'
    tools.each do |t|
      path = ask("#{t} executable", 'PATH')
      c['paths'][t] = path unless path == 'PATH'
    end
    unless c['agent'] == 'codex'
      c['gateway'] = Integer(ask('Loopback gateway port','4100'))
      c['provider'] = ask('Primary local, openrouter or nvidia','local')
      if c['provider'] != 'local'
        c['budget'] = ask('Cloud may expose content. zero/free block unverifiable prices. paid approves charges','zero')
        c['model'] = ask('Provider model ID')
        c['fallback'] = ask('Experimental local fallback?','no') == 'yes'
      end
      if c['provider']=='local' || c['fallback']
        c['ollama'] = Integer(ask('Existing or planned local Ollama port','11434'))
        puts 'Start with a small quantized tool-capable model. Verify RAM and disk before download.'
        puts inventory(c).join(', ') if ask('Discover existing local models?','no') == 'yes'
        c['local'] = ask('Local model ID with tag')
        c['download'] = ask('Allow separate pull command for this model?','no') == 'yes'
      end
      c['context'] = Integer(ask('Requested context','4096'))
      c['output'] = Integer(ask('Output limit','512'))
    end
    validate(c)
  end

  def binary(c,t)
    return c['paths'][t] if c['paths'].key?(t)
    ENV.fetch('PATH','').split(File::PATH_SEPARATOR).each do |dir|
      next unless dir.start_with?('/')
      path = File.join(dir,t)
      return path if File.file?(path) && File.executable?(path)
    end
    nil
  end

  def needed(c)
    list = []
    list << 'codex' if %w[both codex].include?(c['agent'])
    list << 'claude' if %w[both claude].include?(c['agent'])
    list << 'litellm' unless c['agent']=='codex'
    list
  end

  def secure_path(p)
    loop do
      require_ok(!File.symlink?(p), 'Remove symlink from managed path')
      break if File.dirname(p)==p
      p = File.dirname(p)
    end
  end

  def preflight(c, installed=false)
    hardware(c)
    errors = []
    check = lambda do |name, ok, fix|
      event(name,ok ? 'PASS' : 'FAIL',ok ? 'ready' : 'blocked','ready',fix)
      errors << name unless ok
    end
    event('runtime','PASS',"#{RUBY_VERSION} #{RUBY_PLATFORM.split('-').first}")
    check.call('unix ownership',%w[macOS Linux].include?(platform) || platform.start_with?('WSL'), 'Use a tested Unix environment')
    check.call('privileges',Process.uid != 0,'Run as ordinary user') unless platform=='Windows'
    check.call('profile',c['security']=='standard','Strict unavailable. Use an independently isolated instance for standard mode')
    check.call('account',!c['account'],'Provision an account separately')
    %w[root workspace].each do |k|
      path = c[k]
      secure_path(path)
      existing = File.exist?(path)
      target = existing ? path : File.dirname(path)
      good = File.directory?(target) && File.owned?(target) && File.writable?(target) && (File.stat(target).mode & 0o022).zero?
      good &&= existing == (installed || (k=='workspace' && c['reuse']))
      check.call(k,good,'Check ownership, parent directory, write permissions and reuse choice')
    end
    tools.each do |tool|
      p = binary(c,tool)
      good = p && File.file?(p) && File.executable?(p)
      if needed(c).include?(tool)
        check.call(tool,good,'Install official CLI or set paths')
      else
        event(tool,good ? 'PASS' : 'SKIPPED',good ? 'detected' : 'optional')
      end
    end
    %w[AGENTS.md CLAUDE.md .env .venv .claude .codex].each do |entry|
      present = File.exist?(File.join(c['workspace'],entry))
      event(entry,present ? 'WARNING' : 'SKIPPED',present ? 'existing workspace entry' : 'absent','presence only','review before launching agents')
    end
    %w[HTTPS_PROXY HTTP_PROXY ALL_PROXY VIRTUAL_ENV OPENROUTER_API_KEY NVIDIA_API_KEY].each do |k|
      event(k,ENV.key?(k) ? 'WARNING' : 'SKIPPED',ENV.key?(k) ? 'present' : 'absent','presence only')
    end
    unless c['agent']=='codex' || installed
      begin
        TCPServer.open('127.0.0.1',c['gateway']) { |s| s.close }
        check.call('loopback',true,'none')
      rescue SystemCallError
        check.call('loopback',false,'Choose a free gateway port or review network policy')
      end
    end
    event('provider TLS and pricing','SKIPPED','no external preflight requests')
    event('GPU and dependency compatibility','SKIPPED','manual review required')
    require_ok(errors.empty?, 'Preflight failed')
  end
end
