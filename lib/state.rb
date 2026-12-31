module Sandbox
  def write(path,body)
    File.open(path,File::WRONLY|File::CREAT|File::EXCL,0600) { |io| io.write(body); io.fsync }
  end

  def private_dir(path)
    secure_path(path)
    require_ok(File.directory?(path) && File.owned?(path) && (File.stat(path).mode & 077).zero?,'Require owned private directory mode 0700')
  end

  def read(path)
    require_ok(!File.symlink?(path) && File.file?(path) && File.size(path)<=65536,'Check input file')
    File.read(path)
  end

  def active(root)
    private_dir(root)
    ids = JSON.parse(read(File.join(root,'current')))
    require_ok(ids.is_a?(Array) && ids.length.between?(1,2) && ids.all? { |id| id.is_a?(String) && id.match?(/\Ag-[a-f0-9]{24}\z/) },'Invalid state pointer')
    ids
  end

  def load_generation(root,id)
    dir = File.join(root,id)
    private_dir(dir)
    c = validate(JSON.parse(read(File.join(dir,'config.json'))))
    require_ok(c['root']==root && c['security']=='standard' && !c['account'],'Unrecognized state')
    [c,dir]
  end

  def switch(root,ids)
    tmp = File.join(root,"pending-#{SecureRandom.hex(12)}")
    write(tmp,JSON.generate(ids))
    File.rename(tmp,File.join(root,'current'))
  end

  def commit(c,old=nil)
    root = c['root']
    require_ok(c['security']=='standard' && !c['account'],'Unsupported policy')
    unless old
      Dir.mkdir(root,0700)
      made_root = true
    end
    private_dir(root)
    id = "g-#{SecureRandom.hex(12)}"
    dir = File.join(root,id)
    Dir.mkdir(dir,0700)
    made_generation = true
    write(File.join(dir,'config.json'),JSON.pretty_generate(c))
    write(File.join(dir,'gateway.yaml'),JSON.pretty_generate(routes(c))) unless c['agent']=='codex'
    if !old && !c['reuse']
      Dir.mkdir(c['workspace'],0700)
      made_workspace = true
    end
    require_ok(!old || active(root).first==old,'State changed')
    switch(root,[id,old].compact)
  rescue StandardError
    Dir.rmdir(c['workspace']) if made_workspace && Dir.empty?(c['workspace'])
    if made_generation
      %w[config.json gateway.yaml].each do |name|
        path = File.join(dir,name)
        File.unlink(path) if File.file?(path)
      end
      Dir.rmdir(dir) if Dir.empty?(dir)
    end
    Dir.rmdir(root) if made_root && Dir.empty?(root)
    raise
  end

  def context(c)
    secure_path(c['workspace'])
    Dir.chdir(c['workspace']) do
      TEMPLATES.each do |name,text|
        next if File.exist?(name) || File.symlink?(name)
        write(name,text.gsub('{{project}}',c['name']))
      end
    end
  end
end
