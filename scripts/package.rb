require 'digest'
require 'fileutils'
require 'json'
Dir.chdir(File.expand_path('..',__dir__))
Dir.mkdir('dist',0700)
files = ['bin/ai-dev-sandbox','LICENSE','NOTICE.md','README.md','SECURITY.md','RELEASE.md','PROJECT_STATUS.md','CONTRIBUTING.md','configs/config.example.json'] + Dir['docs/*.md']
files.each do |file|
  target = File.join('dist',file)
  FileUtils.mkdir_p(File.dirname(target))
  FileUtils.cp(file,target,preserve:false)
end
File.chmod(0755,'dist/bin/ai-dev-sandbox')
Dir.chdir('dist') do
  app = {type:'application',name:'ai-dev-sandbox',version:'0.1.0',licenses:[{license:{id:'MIT'}}],
         hashes:[{alg:'SHA-256',content:Digest::SHA256.file('bin/ai-dev-sandbox').hexdigest}]}
  File.write('sbom.json',JSON.pretty_generate({bomFormat:'CycloneDX',specVersion:'1.5',version:1,metadata:{component:app},components:[]}))
  paths = (files+['sbom.json']).sort
  File.write('SHA256SUMS',paths.map { |p| "#{Digest::SHA256.file(p).hexdigest}  #{p}\n" }.join)
end
