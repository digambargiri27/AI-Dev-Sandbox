module Sandbox
  PROBE = <<~'CHILD'
    require 'socket'
    Dir.chdir('/work')
    File.write('test','ok')
    abort unless File.read('test')=='ok'
    File.unlink('test')
    abort if File.exist?('test')
    puts 'workspace'
    %w[/outside/canary /outside/mock /outside/unlisted link].each do |file|
      begin
        File.open(file,'r') {}
        abort
      rescue Errno::EACCES, Errno::EPERM, Errno::ENOENT
        puts file
      end
    end
    begin
      File.open('/outside/write','wx') {}
      abort
    rescue Errno::EACCES, Errno::EPERM, Errno::ENOENT, Errno::EROFS
      puts 'outside-write'
    end
    abort if Process.uid.zero?
    abort unless File.read('/proc/self/status').match?(/^NoNewPrivs:\s+1$/)
    puts 'no-new-privileges'
    abort if File.readlink('/proc/self/ns/net')==ARGV.fetch(0)
    abort unless Socket.getifaddrs.all? { |i| i.name=='lo' }
    puts 'isolated-network-namespace'
  CHILD

  def security(c)
    event('agent enforcement','UNSUPPORTED','agent shell unverified','verified containment','keep strict blocked')
    if platform!='Linux' || !File.executable?('/usr/bin/bwrap')
      event('namespace probe','UNSUPPORTED','requires native Linux and bubblewrap','isolated test process','use disposable Linux VM')
      return 3
    end
    require_ok(Process.uid!=0,'Run unprivileged')
    secure_path(c['workspace'])
    Dir.mktmpdir('controls-',c['root']) do |outside|
      Dir.mktmpdir('probe-',c['workspace']) do |work|
        %w[canary mock unlisted].each { |n| write(File.join(outside,n),'synthetic') }
        File.symlink('/outside/canary',File.join(work,'link'))
        args = %w[/usr/bin/bwrap --unshare-all --die-with-parent --new-session --cap-drop ALL --clearenv --ro-bind /usr /usr --proc /proc --dev /dev]
        %w[/lib /lib64].each { |p| args.concat(['--ro-bind',p,p]) if File.directory?(p) }
        args.concat(['--bind',work,'/work','--ro-bind',outside,'/outside','--tmpfs','/outside','--remount-ro','/outside',
                     '/usr/bin/ruby','--disable-gems','-e',PROBE,File.readlink('/proc/self/ns/net')])
        output,_,status = Open3.capture3(*args)
        require_ok(status.success? && output.lines.size==8 && Dir.children(work)==['link'] && !File.exist?(File.join(outside,'write')),'Namespace probe failed or unavailable')
        output.lines.each { |line| event(line.strip,'PASS','synthetic namespace control matched','isolated fixture') }
      end
    end
    %w[DNS direct-IP inference].each { |name| event(name,'SKIPPED','requires independent endpoint controls') }
    3
  end
end
