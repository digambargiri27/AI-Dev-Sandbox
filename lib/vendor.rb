module Sandbox
  # Accept only already extracted, standalone native executables.
  def vendor(argv)
    require_ok(argv.length==5 && argv.last=='--confirm','vendor TOOL ABS_SOURCE SHA256 ABS_BIN_DIR --confirm')
    tool,source,digest,dir = argv.first(4)
    require_ok(%w[codex claude ollama].include?(tool),'Select codex, claude or ollama')
    require_ok(%w[macOS Linux].include?(platform) && Process.uid!=0,'Requires an ordinary native Unix user')
    require_ok([source,dir].all? { |p| File.expand_path(p)==p },'Specify absolute paths')
    private_dir(dir)
    secure_path(source)
    require_ok(File.file?(source) && digest.match?(/\A[a-f0-9]{64}\z/),'Require a regular file and independently verified SHA-256')
    target = File.join(dir,tool)
    tmp = File.join(dir,".vendor-#{SecureRandom.hex(12)}")
    created = false
    begin
      File.open(tmp,File::EXCL|File::WRONLY|File::CREAT,0600) do |out|
        created = true
        File.open(source,'rb') { |input| IO.copy_stream(input,out) }
        out.fsync
      end
      require_ok(Digest::SHA256.file(tmp).hexdigest==digest,'Checksum mismatch')
      magic = File.binread(tmp,4).unpack1('H*')
      expected = platform=='macOS' ? %w[cffaedfe feedfacf cafebabe cafebabf] : ['7f454c46']
      require_ok(expected.include?(magic),'Expected a native executable for this operating system')
      File.chmod(0700,tmp)
      File.link(tmp,target)
      event('vendor installation','PASS','pinned file installed without executing')
      0
    ensure
      File.unlink(tmp) if created
    end
  end
end
