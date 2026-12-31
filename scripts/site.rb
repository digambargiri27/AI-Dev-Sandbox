require 'cgi'
require 'json'
require 'fileutils'
Dir.chdir(File.expand_path('..',__dir__))
out = 'site'
abort 'unsafe output' if File.symlink?(out)
FileUtils.mkdir_p(out)
repo = ENV.fetch('DOCS_REPOSITORY','')
abort 'Invalid repository slug' unless repo.empty? || repo.match?(/\A[\w.-]+\/[\w.-]+\z/)
pages = %w[getting-started builds architecture platforms providers security operations troubleshooting faq references].map { |p| "docs/#{p}.md" } + ['CONTRIBUTING.md']
def escape(s)
  CGI.escapeHTML(s)
end
def page(p)
  p=='docs/getting-started.md' ? 'index.html' : File.basename(p,'.md').downcase+'.html'
end
def render(text)
  code = false
  html = text.lines.map do |line|
    if line.start_with?('~~~','```')
      code = !code
      next code ? '<pre><code>' : '</code></pre>'
    end
    next escape(line) if code
    s = escape(line.strip).gsub(/\[([^\]]+)\]\((https:\/\/[^)]+)\)/,'<a href="\2">\1</a>')
    if s.start_with?('## ')
      "<h2>#{s[3..-1]}</h2>"
    elsif s.start_with?('# ')
      "<h1>#{s[2..-1]}</h1>"
    else
      "<p>#{s}</p>"
    end
  end.join
  abort 'Open fence' if code
  html
end
index = pages.map { |p| [page(p),File.readlines(p).first[2..-1].strip,File.read(p)] }
nav = index.map { |url,title,_| %Q{<a href="#{url}">#{escape(title)}</a>} }.join
File.write("#{out}/search.js",<<~JS)
  const pages = #{JSON.generate(index)};
  const search = document.querySelector('input');
  search.addEventListener('input', () => {
    const query = search.value.trim().toLowerCase();
    const results = document.querySelector('#results');
    results.textContent = '';
    if (!query) return;
    for (const [href,title,text] of pages) {
      const i = text.toLowerCase().indexOf(query);
      if (i < 0) continue;
      const a = document.createElement('a');
      a.href = href;
      a.textContent = title + ' · ' + text.slice(i,i+64);
      results.append(a);
    }
    if (!results.children.length) results.textContent = 'No matches';
  });
JS
download = repo.empty? ? 'Preview · no published downloads' : %Q{<a href="https://github.com/#{repo}/releases">Downloads</a>}
index.each do |url,title,text|
  File.write("#{out}/#{url}",<<~HTML)
    <!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>#{escape(title)} | AI-Dev-Sandbox</title>
    <style>
    *{box-sizing:border-box}body{margin:auto;max-width:1120px;background:#f5f7f6;color:#183136;font:17px/1.65 system-ui}
    header{background:#123538;color:#fff;padding:1.4rem 4%;border-bottom:5px solid #58cdb3}header a{color:white}
    section{display:grid;grid-template-columns:16rem minmax(0,1fr);gap:4%;padding:4%}nav a{display:block;padding:.35em 0}
    a{color:#006456;text-underline-offset:.22em}main{min-width:0}h1{font-size:2.3rem;line-height:1.12;margin-top:0}
    h2{margin-top:1.6em;line-height:1.22}pre{overflow:auto;background:#15343c;color:#dcfff7;padding:1em;border-radius:8px}
    input{padding:.8em;width:100%;font:inherit;border:1px solid #507577;border-radius:6px}#results{background:white;overflow-wrap:anywhere}
    @media(max-width:720px){section{display:block}nav{margin-bottom:2em}nav a{display:inline-block;margin-right:.8em}h1{font-size:2rem}}
    </style><header><strong>AI-Dev-Sandbox</strong> / 0.1.0 · #{download}</header>
    <section><nav><input type="search" placeholder="Search manual" aria-label="Search manual"><div aria-live="polite" id="results"></div>#{nav}</nav>
    <main>#{render(text)}</main></section><script src="search.js"></script></html>
  HTML
end
Dir["#{out}/*.html"].each do |path|
  html = File.read(path)
  abort 'Missing heading' unless html.scan('<h1>').size==1
  html.scan(/(?:href|src)="([^"]+)"/).flatten.each do |url|
    abort 'Broken link' unless url.start_with?('https://') || File.file?(File.join(out,url))
  end
end
puts "#{index.length} pages built and internal links checked"
