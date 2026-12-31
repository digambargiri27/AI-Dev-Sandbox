require 'open3'
Dir.chdir(File.expand_path('..',__dir__))
RULES = {
  'personal path'=>%r{(?:/(?:Users|home)/|[A-Za-z]:[\\/]Users[\\/])[^/\\\s]+}i,
  'credential'=>/(?:sk-[a-z0-9_-]{18,}|gh[pousr]_[a-z0-9]{20,}|github_pat_[\w]{20,}|AKIA[A-Z0-9]{16}|nvapi-[\w-]{16,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)/i,
  'assignment'=>/(?:password|api[_-]?key|access_token|master_key)["']?[ \t]*[:=][ \t]*["']?(?!os\.environ)[a-zA-Z0-9_+\/-]{16,}/i,
  'email'=>/[\w.+-]+@[\w.-]+\.[a-z]{2,}/i,
  'address'=>/\b(?!127\.0\.0\.1\b)(?:\d{1,3}\.){3}\d{1,3}\b/,
  'authenticated URL'=>%r{[a-z][a-z0-9+.-]*://[^/\s:@]+:[^/\s@]+@}i,
  'private service token'=>/(?:xox[baprs]-[\w-]{12,}|glpat-[\w-]{15,}|AIza[\w-]{35})/,
  'bearer'=>/Bearer\s+[\w.\-]{16,}/i
}.freeze
def inspect_bytes(data)
  abort 'Binary or unrecognized content requires manual review' if data.include?("\0")
  RULES.each { |name,pattern| abort "Review required (#{name}). Content suppressed." if data.b.match?(pattern) }
end
abort 'Detector self-test failed' unless RULES['credential'].match?('sk-'+'z'*24)
count = 0
Dir.glob('**/*',File::FNM_DOTMATCH).sort.each do |path|
  next if path=='.git' || path.start_with?('.git/')
  abort 'Symlink rejected' if File.symlink?(path)
  next if File.directory?(path)
  abort 'Unexpected file type or size' unless File.file?(path) && File.size(path)<8_000_000
  abort 'Private filename rejected' if File.basename(path).match?(/\A(?:\.env(?!\.example\z)|auth\.json|.*\.(?:pem|key|log)\z)/)
  inspect_bytes(path)
  inspect_bytes(File.binread(path))
  count += 1
end
puts "#{count} files scanned"
if File.directory?('.git')
  def git(*args)
    out,_,status = Open3.capture3('git','--no-replace-objects',*args)
    abort 'History scan unavailable' unless status.success?
    out
  end
  abort 'Require full history' unless git('rev-parse','--is-shallow-repository').strip=='false'
  names = git('ls-files','-z').split("\0").sort
  abort 'Tracked files differ from reviewed candidate' unless names==File.readlines('publication-files.txt',chomp:true).sort
  inspect_bytes(git('for-each-ref','--format=%(refname)'))
  inspect_bytes(git('log','--all','--format=%B','--name-only'))
  git('rev-list','--objects','--all').lines.each do |line|
    id = line.split.first
    next unless %w[blob tag].include?(git('cat-file','-t',id).strip)
    inspect_bytes(git('cat-file','-p',id))
  end
  puts 'Reachable history scanned'
elsif File.exist?('.git')
  abort 'Use standalone full clone for history scan'
else
  puts 'No local Git metadata. History skipped.'
end
