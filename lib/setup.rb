module Sandbox
  def bounded(args,seconds=8)
    reader,writer = IO.pipe
    pid = Process.spawn({'PATH'=>ENV.fetch('PATH','')},[args.first,args.first],*args.drop(1),
                        unsetenv_others:true,in:File::NULL,out:writer,err:File::NULL,pgroup:true)
    writer.close
    limit = Process.clock_gettime(Process::CLOCK_MONOTONIC)+seconds
    output = +''
    loop do
      part = reader.read_nonblock(4096,exception:false)
      output << part if part.is_a?(String) && output.bytesize < 8192
      if Process.waitpid(pid,Process::WNOHANG)
        pid = nil
        tail = reader.read_nonblock(4096,exception:false)
        output << tail if tail.is_a?(String)
        return $?.success? ? output : nil
      end
      require_ok(Process.clock_gettime(Process::CLOCK_MONOTONIC)<limit,'Subprocess timeout')
      sleep 0.02 if part==:wait_readable
    end
  ensure
    if pid
      begin
        Process.kill('KILL',-pid)
      rescue Errno::ESRCH
        # Child exited between poll and timeout.
      end
      Process.waitpid(pid)
    end
    writer.close if writer && !writer.closed?
    reader.close if reader
  end

  def hardware(c)
    return if platform=='Windows' || platform=='unknown'
    os = bounded(['/usr/bin/uname','-r']) if File.executable?('/usr/bin/uname')
    event('kernel',os ? 'PASS' : 'SKIPPED',os.to_s[/\A[0-9.]+/] || 'unknown')
    path = File.dirname(c['root'])
    if File.directory?(path) && File.executable?('/bin/df')
      free = bounded(['/bin/df','-Pk',path]).to_s.lines.last.to_s.split[3].to_i / 1048576
      event('disk GiB',free>=10 ? 'PASS' : 'WARNING',free,'10 GiB suggested','compare with model size')
    end
    if platform=='macOS'
      ram = bounded(['/usr/sbin/sysctl','-n','hw.memsize']).to_s.to_i / 1073741824
    elsif File.readable?('/proc/meminfo')
      ram = File.read('/proc/meminfo')[/MemAvailable:\s+(\d+)/,1].to_i / 1048576
    end
    if ram && ram>0
      event('RAM GiB (macOS total, Linux available)','PASS',ram,'estimate',ram>=16 ? 'try a quantized 7B tool model' : 'start with a quantized 1-3B model')
    else
      event('RAM','SKIPPED','unknown')
    end
  rescue SystemCallError
    event('hardware','WARNING','restricted','readable metrics','check capacity manually')
  end

  def bootstrap(argv)
    require_ok(argv.length==4 && argv.last=='--confirm','bootstrap ABS_PYTHON ABS_NEW_VENV ABS_WHEELHOUSE --confirm')
    python,dest,wheels = argv.first(3)
    require_ok([python,dest,wheels].all? { |p| File.expand_path(p)==p },'Use absolute paths')
    require_ok(platform!='Windows' && Process.uid!=0,'Use unprivileged Unix')
    secure_path(dest)
    private_dir(File.dirname(dest))
    private_dir(wheels)
    lock = File.join(wheels,'requirements.lock')
    lines = read(lock).lines.map(&:strip).reject(&:empty?)
    require_ok(lines.any? { |l| l.start_with?('litellm==') } && lines.all? { |l| l.match?(/\A[\w.-]+==[\w.+-]+( --hash=sha256:[a-f0-9]{64})+\z/) },'Supply reviewed pinned wheel hashes')
    Dir.mkdir(dest,0700)
    require_ok(bounded([python,'-I','-m','venv',dest],120),'venv setup failed. Inspect partial destination')
    pip = [File.join(dest,'bin','python'),'-I','-m','pip','--isolated','--disable-pip-version-check']
    require_ok(bounded(pip+['install','--no-index','--no-deps','--only-binary=:all:','--require-hashes','--find-links',wheels,'-r',lock],600),'Offline install failed')
    require_ok(bounded(pip+['check'],60) && File.executable?(File.join(dest,'bin','litellm')),'Incomplete gateway dependencies')
    event('virtual environment','PASS','installed from reviewed wheelhouse')
    0
  end
end
