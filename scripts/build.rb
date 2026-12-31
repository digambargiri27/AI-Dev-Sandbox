Dir.chdir(File.expand_path('..',__dir__))
templates = Dir['templates/*.md'].sort.map { |p| [File.basename(p),File.read(p)] }.to_h
source = "#!/usr/bin/env ruby\nmodule Sandbox\n  TEMPLATES = #{templates.inspect}.freeze\nend\n"
%w[core vendor setup routes validation state probe cli].each { |n| source << File.read("lib/#{n}.rb") }
source << "exit Sandbox.run(ARGV) if __FILE__ == $PROGRAM_NAME\n"
target = 'bin/ai-dev-sandbox'
if ARGV.include?('--check')
  abort 'Stale executable' unless File.read(target)==source
else
  File.write(target,source)
  File.chmod(0755,target)
end
