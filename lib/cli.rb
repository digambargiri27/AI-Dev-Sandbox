module Sandbox
  HELP = <<~TEXT
    ai-dev-sandbox [install|preflight] [--config FILE] [--dry-run]
    ai-dev-sandbox configure --config FILE [--dry-run]
    ai-dev-sandbox COMMAND [--root DIR]
    ai-dev-sandbox bootstrap ABS_PYTHON ABS_NEW_VENV ABS_WHEELHOUSE --confirm
    ai-dev-sandbox vendor TOOL ABS_SOURCE SHA256 ABS_BIN_DIR --confirm
    Commands: status doctor verify infer-local test-local security-test context serve pull
              login codex claude repair upgrade rollback uninstall
    uninstall requires --confirm and archives state. No workspace removal.
    upgrade regenerates configuration only. Strict mode is unavailable.
    --version  --help
  TEXT

  def main(argv)
    cmd = argv.shift || 'install'
    return puts HELP if %w[help --help -h].include?(cmd)
    return puts VERSION if %w[version --version].include?(cmd)
    return bootstrap(argv) if cmd=='bootstrap'
    return vendor(argv) if cmd=='vendor'
    opts = {}
    until argv.empty?
      key = argv.shift
      require_ok(!opts.key?(key) && %w[--config --root --dry-run --confirm].include?(key),'Invalid option')
      opts[key] = %w[--root --config].include?(key) ? argv.shift : true
      require_ok(opts[key],'Missing argument')
    end
    require_ok(!opts['--dry-run'] || %w[install configure preflight].include?(cmd),'Dry run unsupported for this command')
    if %w[install preflight configure].include?(cmd)
      require_ok(!opts['--root'],'Set root in configuration')
      c = opts['--config'] ? validate(JSON.parse(read(opts['--config']))) : wizard
      root = c['root']
      old = nil
      if File.exist?(root)
        old = active(root).first
        prev,_ = load_generation(root,old)
        require_ok(prev['workspace']==c['workspace'],'Workspace relocation unsupported')
        require_ok(cmd!='install' || prev==c,'Use configure for changes')
      end
      require_ok(old || cmd!='configure','Install first')
      preflight(c,!!old)
      return 0 if cmd=='preflight' || opts['--dry-run'] || prev==c
      commit(c,old)
      event('configuration','PASS','generation activated')
      return 0
    end
    require_ok(!opts['--config'],'Use --root with installed state')
    root = File.expand_path(opts['--root'] || defaults['root'])
    ids = active(root)
    c,dir = load_generation(root,ids.first)
    case cmd
    when 'status'
      event('configuration','PASS',c.values_at('agent','provider','security'))
    when 'doctor'
      preflight(c,true)
      needed(c).each do |tool|
        version = bounded([binary(c,tool),'--version']).to_s[/\d+\.\d+(?:\.\d+)?/]
        event(tool+' version',version ? 'PASS' : 'WARNING',version || 'unknown')
      end
      unless c['agent']=='codex'
        require_ok(JSON.parse(read(File.join(dir,'gateway.yaml')))==routes(c),'Run repair')
      end
    when 'security-test' then return security(c)
    when 'test-local'
      require_ok(c['provider']=='local' && c['agent']!='codex','Select a local gateway')
      local_suite(c,secret('gateway client key'))
    when 'verify','infer-local'
      require_ok(c['agent']!='codex','Check login with the official CLI')
      require_ok(cmd!='infer-local' || c['provider']=='local','External inference disabled')
      verify(c,secret('gateway client key'),cmd=='infer-local')
    when 'context' then context(c)
    when 'serve','pull','codex','claude','login'
      preflight(c,true)
      if cmd=='serve'
        require_ok(JSON.parse(read(File.join(dir,'gateway.yaml')))==routes(c),'Run repair')
      end
      launch(c,cmd,dir)
    when 'repair','upgrade'
      preflight(c,true)
      commit(c,ids.first)
    when 'rollback'
      require_ok(ids.length==2,'No previous configuration')
      prior,_ = load_generation(root,ids.last)
      preflight(prior,true)
      switch(root,ids.reverse)
    when 'uninstall'
      require_ok(opts['--confirm'],'Specify --confirm to archive state')
      target = root+'.archive'
      require_ok(!File.exist?(target) && !File.symlink?(target),'Archive exists')
      File.rename(root,target)
    else raise Blocked,'Unknown command. See --help'
    end
    0
  end

  def run(argv)
    main(argv) || 0
  rescue Blocked => e
    event('operation','FAIL','blocked','safe completion',e.message)
    2
  rescue StandardError => e
    event('operation','FAIL',e.class.name,'safe completion','Check JSON, paths, service availability and permissions')
    1
  end
end
