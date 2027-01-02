# Run after jekyll build. Nokogiri is already a GitHub Pages dependency.
require "nokogiri"
require "pathname"
require "uri"
require "json"
require "yaml"
require "time"

root = Pathname.new(ARGV.fetch(0, "_site")).expand_path
abort "Build the site first: #{root} is missing" unless root.directory?
config = YAML.load_file("_config.yml")
author = YAML.load_file("_data/authors.yml").fetch(config.fetch("author"))
canonical_origin = URI(config.fetch("url"))
errors = []
files = root.glob("**/*.html")
pages = files.to_h { |file| [file, Nokogiri::HTML(file.read)] }

%w[index.html about/index.html projects/index.html writing/index.html contact/index.html meta/hello-world/index.html projects/matching-survey-responses/index.html projects/seatdata/index.html projects/first-amendment/index.html 404.html].each do |path|
  errors << "Missing preserved or expected route: #{path}" unless (root + path).file?
end

pages.each do |file, doc|
  label = file.relative_path_from(root)
  errors << "#{label}: expected one h1" unless doc.css("h1").size == 1
  errors << "#{label}: missing title" if doc.at_css("title")&.text.to_s.strip.empty?
  errors << "#{label}: duplicate title or description" unless doc.css("title").size == 1 && doc.css("meta[name='description']").size == 1
  %w[description twitter:card twitter:site].each do |name|
    errors << "#{label}: missing #{name}" if doc.at_css("meta[name='#{name}']")&.[]("content").to_s.strip.empty?
  end
  %w[og:title og:description og:image].each do |name|
    errors << "#{label}: missing #{name}" if doc.at_css("meta[property='#{name}']")&.[]("content").to_s.strip.empty?
  end
  route = "/" + label.to_s.sub(/index\.html$/, "")
  expected_canonical = config.fetch("url") + route
  errors << "#{label}: wrong canonical URL" unless doc.at_css("link[rel='canonical']")&.[]("href") == expected_canonical
  errors << "#{label}: duplicate canonical URL" unless doc.css("link[rel='canonical']").size == 1
  doc.css("script[type='application/ld+json']").each do |script|
    identity = JSON.parse(script.text)
    errors << "#{label}: missing structured-data name" if identity["name"].to_s.empty?
  rescue JSON::ParserError
    errors << "#{label}: invalid structured data"
  end
  ids = doc.css("[id]").map { |node| node["id"] }
  errors << "#{label}: duplicate IDs" unless ids.uniq == ids
  doc.css("img").each { |img| errors << "#{label}: image needs alt" if img["alt"].nil? }
  doc.css("a[href], img[src], script[src], link[href]").each do |node|
    ref = node["href"] || node["src"]
    next if ref.nil? || ref.empty?
    if ref.start_with?("mailto:")
      errors << "#{label}: inconsistent email #{ref}" unless ref == "mailto:#{config.fetch('email')}"
      next
    end
    uri = URI.parse(ref)
    next if uri.scheme && !%w[http https].include?(uri.scheme)
    next if uri.host && uri.host != canonical_origin.host
    path = URI::DEFAULT_PARSER.unescape(uri.path.to_s)
    target = if path.empty?
      file
    elsif path.start_with?("/")
      root + path.delete_prefix("/")
    else
      file.dirname + path
    end.cleanpath
    target += "index.html" if target.directory?
    errors << "#{label}: missing local target #{ref}" unless target.file?
    if uri.fragment && !uri.fragment.empty? && pages.key?(target)
      fragment = URI::DEFAULT_PARSER.unescape(uri.fragment)
      errors << "#{label}: missing fragment #{ref}" unless pages[target].css("[id]").any? { |item| item['id'] == fragment }
    end
  rescue URI::InvalidURIError
    errors << "#{label}: invalid URL #{ref}"
  end
end

%w[index.html about/index.html projects/index.html writing/index.html contact/index.html].each do |path|
  doc = pages[root + path]
  errors << "#{path}: standalone page has a synthetic article date" if doc&.at_css("meta[property='article:published_time']")
end
%w[projects/seatdata/index.html projects/first-amendment/index.html].each do |path|
  doc = pages[root + path]
  errors << "#{path}: public drafting scaffolding" if doc&.text&.match?(/Draft for review|Draft placeholder|what .*should.*be added/i)
end
post = pages[root + "meta/hello-world/index.html"]
errors << "Original post lost its visible publication date" unless post&.css("time")&.any? { |time| time["datetime"].to_s.start_with?("2025-06-21") }
homepage = pages[root + "index.html"]
errors << "Homepage name changed" unless homepage&.at_css("h1")&.text&.strip == config.fetch("title")
errors << "Homepage headline changed" unless homepage&.at_css(".mast .deck")&.text&.strip == "Economics, institutions, and technology"
errors << "Introductory post is featured as recent work" if homepage&.text&.match?(/Hello, World!|Recent Posts/)
errors << "Stale coming-soon copy" if pages.values.any? { |doc| doc.text.match?(/coming soon/i) }
%w[README.md Gemfile Gemfile.lock script/check-site.rb _templates/project-case-study.md docs/].each do |path|
  errors << "Authoring file was published: #{path}" if (root + path).exist?
end
errors << "CNAME changed" unless (root + "CNAME").read.strip == "israelfulton.com"
errors << "Author profile is missing" unless author.fetch("name") == "Israel Fulton"

# Search visibility: preserve indexability of substantive pages while keeping
# utility/archive pages accessible without promoting them in the sitemap.
excluded_routes = %w[/404.html /meta/hello-world/]
sitemap = Nokogiri::XML((root + "sitemap.xml").read).remove_namespaces!
errors << "Invalid sitemap XML" unless sitemap.errors.empty?
sitemap_urls = sitemap.css("url > loc").map(&:text)
errors << "Duplicate sitemap URLs" unless sitemap_urls.uniq == sitemap_urls
pages.each do |file, doc|
  route = "/" + file.relative_path_from(root).to_s.sub(/index\.html$/, "")
  noindex = doc.css("meta[name='robots']").any? { |tag| tag["content"].to_s.downcase.split(/[\s,]+/).include?("noindex") }
  errors << "#{route}: incorrect indexing rule" unless noindex == excluded_routes.include?(route)
  in_sitemap = sitemap_urls.include?(config.fetch("url") + route)
  errors << "#{route}: incorrect sitemap inclusion" unless in_sitemap == !excluded_routes.include?(route)
end

schemas = ->(path) { pages.fetch(root + path).css("script[type='application/ld+json']").map { |script| JSON.parse(script.text) rescue {} } }
website = schemas.call("index.html").find { |item| item["@type"] == "WebSite" }
errors << "Homepage needs consistent WebSite identity" unless website && website["name"] == config.fetch("title") && website["url"] == config.fetch("url") + "/"
profile = schemas.call("about/index.html").find { |item| item["@type"] == "ProfilePage" }
person = profile && profile["mainEntity"]
errors << "About needs a matching ProfilePage identity" unless profile && profile["url"] == config.fetch("url") + "/about/" && person && person["@type"] == "Person" && person["name"] == author.fetch("name") && person["sameAs"] == config.fetch("social").fetch("links")

# Shared links must use each page's raster card, with matching accessible
# metadata and actual file dimensions rather than a missing or portrait asset.
{
  "index.html" => "home",
  "about/index.html" => "about",
  "projects/index.html" => "projects",
  "writing/index.html" => "writing",
  "contact/index.html" => "contact",
  "projects/seatdata/index.html" => "seatdata",
  "projects/first-amendment/index.html" => "first-amendment",
  "projects/matching-survey-responses/index.html" => "matching-survey-responses"
}.each do |page_path, slug|
  doc = pages.fetch(root + page_path)
  expected_image = config.fetch("url") + "/assets/images/social/#{slug}.png"
  errors << "#{slug}: incorrect social image" unless doc.css("meta[property='og:image']").size == 1 && doc.at_css("meta[property='og:image']")["content"] == expected_image && doc.at_css("meta[name='twitter:image']")["content"] == expected_image
  errors << "#{slug}: missing large-image card" unless doc.at_css("meta[name='twitter:card']")["content"] == "summary_large_image"
  image_alt = doc.at_css("meta[property='og:image:alt']")["content"].to_s
  errors << "#{slug}: incorrect card description" if image_alt.empty? || image_alt.include?("Portrait") || image_alt != doc.at_css("meta[name='twitter:image:alt']")["content"]
  png = (root + "assets/images/social/#{slug}.png").binread
  dimensions = png.byteslice(16, 8)&.unpack("N2")
  errors << "#{slug}: invalid social card PNG" unless png.start_with?("\x89PNG\r\n\x1a\n".b) && dimensions == [1200, 630]
  errors << "#{slug}: incorrect image dimensions in metadata" unless doc.at_css("meta[property='og:image:width']")["content"] == "1200" && doc.at_css("meta[property='og:image:height']")["content"] == "630"
end

# A subscriber should receive current work with stable IDs and real dates,
# including essays at their original publication URLs.
feed = Nokogiri::XML((root + "feed.xml").read)
errors << "Invalid Atom XML" unless feed.errors.empty?
ns = { "atom" => "http://www.w3.org/2005/Atom" }
entries = feed.xpath("/atom:feed/atom:entry", ns)
feed_links = entries.map { |entry| entry.at_xpath("atom:link[@rel='alternate']", ns)&.[]("href") }
expected_feed_links = pages.fetch(root + "writing/index.html").css(".writing-list h3 a").map { |link| link["href"] } + pages.fetch(root + "projects/index.html").css(".project-card h3 a").map { |link| URI.join(config.fetch("url"), link["href"]).to_s }
errors << "Writing archive has no entries" if pages.fetch(root + "writing/index.html").css(".writing-list h3 a").empty?
errors << "Project index has no entries" if pages.fetch(root + "projects/index.html").css(".project-card h3 a").empty?
errors << "Feed omits selected writing or research" unless (expected_feed_links - feed_links).empty?
errors << "Feed contains duplicate entries or housekeeping notes" unless feed_links.uniq == feed_links && !feed_links.include?(config.fetch("url") + "/meta/hello-world/")
errors << "Feed author is inconsistent" unless feed.at_xpath("/atom:feed/atom:author/atom:name", ns)&.text == author.fetch("name")
updates = entries.map do |entry|
  link = entry.at_xpath("atom:link[@rel='alternate']", ns)&.[]("href")
  errors << "Feed entry needs a stable HTTPS ID" unless link.to_s.start_with?("https://") && entry.at_xpath("atom:id", ns)&.text == link
  errors << "Feed entry needs a summary" if entry.at_xpath("atom:summary", ns)&.text.to_s.strip.empty?
  published = Time.iso8601(entry.at_xpath("atom:published", ns)&.text.to_s)
  updated = Time.iso8601(entry.at_xpath("atom:updated", ns)&.text.to_s)
  errors << "Feed entry updated before publication" if updated < published
  updated
end
errors << "Feed update timestamp should follow content, not build time" unless updates.any? && Time.iso8601(feed.at_xpath("/atom:feed/atom:updated", ns)&.text.to_s) == updates.max

# AI-agent discovery and project-level structured data.
llms_path = root + "llms.txt"
if llms_path.file?
  llms = llms_path.read
  errors << "llms.txt should start with the site title" unless llms.start_with?("# #{config.fetch('title')}\n")
  errors << "llms.txt missing contact email" unless llms.include?(config.fetch("email"))
  errors << "llms.txt missing SeatData PDF link" unless llms.include?(config.fetch("url") + "/assets/papers/ken-carson-ticket-study.pdf")
  errors << "llms.txt should not include excluded routes" if llms.include?("/meta/hello-world/") || llms.include?("/404.html")
  expected_feed_links.each do |url|
    errors << "llms.txt missing #{url}" unless llms.include?(url)
  end
else
  errors << "Missing llms.txt"
end

projects_collection = schemas.call("projects/index.html").find { |item| item["@type"] == "CollectionPage" }
collection_urls = projects_collection&.dig("mainEntity", "itemListElement")&.map { |item| item["url"] } || []
expected_project_urls = pages.fetch(root + "projects/index.html").css(".project-card h3 a").map { |link| URI.join(config.fetch("url"), link["href"]).to_s }
errors << "Projects page needs CollectionPage ItemList matching published projects" unless projects_collection && collection_urls == expected_project_urls

expected_project_urls.each do |project_url|
  rel_path = URI(project_url).path.delete_prefix("/") + "index.html"
  article = schemas.call(rel_path).find { |item| item["@type"] == "Article" }
  errors << "#{rel_path}: missing valid Article JSON-LD" unless article && article["headline"].to_s.strip != "" && article["url"] == project_url && article.dig("author", "name") == author.fetch("name") && !article["datePublished"].to_s.empty?
  if rel_path == "projects/seatdata/index.html"
    pdf_url = config.fetch("url") + "/assets/papers/ken-carson-ticket-study.pdf"
    errors << "#{rel_path}: missing associatedMedia PDF in Article JSON-LD" unless article&.dig("associatedMedia", "contentUrl") == pdf_url
  end
end

seatdata_doc = pages.fetch(root + "projects/seatdata/index.html")
seatdata_figures = seatdata_doc.css("figure")
errors << "projects/seatdata/index.html: every figure needs a non-empty figcaption" unless seatdata_figures.any? && seatdata_figures.all? { |fig| !fig.at_css("figcaption")&.text.to_s.strip.empty? }
errors << "Ticket study needs the chart viewer" unless seatdata_doc.at_css("dialog.chart-viewer")
seatdata_figures.each_with_index do |fig, i|
  img = fig.at_css("a[href] > img")
  unless img && img.parent["href"] == img["src"] && img["width"].to_i.positive? && img["height"].to_i.positive? && !img["alt"].to_s.strip.empty?
    errors << "Ticket study figure #{i + 1} needs a full-size image link, dimensions and alternative text"
  end
end
errors << "projects/seatdata/index.html: missing summary findings table" unless seatdata_doc.css("table tbody tr").size >= 4

essays = YAML.safe_load_file("_data/writing.yml", permitted_classes: [Date]).select { |piece| piece["kind"] == "Essay" }
latest_date = essays.map { |piece| piece.fetch("date") }.max
lead_url = pages.fetch(root + "writing/index.html").at_css('.paper[data-slot="0"]')&.[]("href")
unless essays.empty? || essays.any? { |piece| piece["date"] == latest_date && piece["url"] == lead_url }
  errors << "Writing must open with the most recent essay"
end

# Every illustrated choice should have an equivalent, ordinary link in the index.
{ "projects" => ".print", "writing" => ".paper" }.each do |section, selector|
  doc = pages.fetch(root + "#{section}/index.html")
  sheets = doc.css(selector).map { |a| a["href"] }
  brief = doc.css(".brief .go").map { |a| a["href"] }
  index = doc.css(".item h3 a").map { |a| a["href"] }
  errors << "#{section}: inconsistent illustrated links" unless sheets == brief && sheets.sort == index.sort && sheets.uniq == sheets
  errors << "#{section}: wrong initial selection" unless doc.at_css(".item.current h3 a")&.[]("href") == sheets.first
end
%w[index.html about/index.html projects/index.html writing/index.html contact/index.html].each do |path|
  doc = pages.fetch(root + path)
  errors << "#{path}: missing illustrated links" if doc.css("a.landmark").empty?
  errors << "#{path}: unexpected theme credit" if doc.at_css("footer")&.text&.include?("Powered by")
end

abort errors.join("\n") unless errors.empty?
puts "PASS: #{files.size} HTML pages; routes, links/fragments, assets, unique metadata, identity/article schema, llms.txt, indexability, sitemap, project share cards, Atom feed, contact consistency, and publishing boundaries."
