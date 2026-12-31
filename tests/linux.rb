load File.expand_path('../bin/ai-dev-sandbox',__dir__)
abort 'Require native Linux' unless Sandbox.platform=='Linux'
abort 'Require bubblewrap' unless File.executable?('/usr/bin/bwrap')
Dir.mktmpdir('fixture-',Dir.pwd) do |d|
  root = File.join(d,'state')
  work = File.join(d,'work')
  Dir.mkdir(root,0700)
  Dir.mkdir(work,0700)
  result = Sandbox.security({'root'=>root,'workspace'=>work})
  abort 'Unexpected certification' unless result==3
  abort 'Canary residue' unless Dir.empty?(root) && Dir.empty?(work)
end
