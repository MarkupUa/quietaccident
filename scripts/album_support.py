"""Render optional albums beside the existing static singles, without runtime dependencies."""
import copy
import html
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlparse, parse_qs

BASE = 'https://quietaccident.com/'
ARTIST = BASE + '#artist'
JSON_LD = r'<script type="application/ld\+json">(.*?)</script>'
SERVICES = [('Spotify', 'spotifyUrl'), ('Apple Music', 'appleMusicUrl'), ('YouTube Music', 'youtubeMusicUrl'), ('Amazon Music', 'amazonMusicUrl'), ('TIDAL', 'tidalUrl'), ('iTunes', 'itunesUrl'), ('Deezer', 'deezerUrl'), ('Audiomack', 'audiomackUrl')]
UI = {
 'en': dict(albums='Albums', singles='Singles', catalogueIntro='Explore the albums of Quiet Accident — complete journeys through dark electronic music, deep bass, driving rhythms and cinematic night-drive atmosphere.', upcoming='UPCOMING ALBUM', debut='DEBUT ALBUM', album='ALBUM', explore='Explore Album ↗', tracklist='Tracklist', tracks='Tracks', duration='Duration', artist='Artist', format='Format', formatAlbum='Album', releaseDate='Release date', released='Released', soon='Coming Soon', presave='Spotify Pre-Save', share='Share Album ↗', home='Home', releases='Releases', breadcrumb='Breadcrumb', membership='Featured on the album', upcomingMembership='Included on the upcoming album', memberText='Discover the complete debut album by Quiet Accident.', upcomingMemberText='Discover the upcoming debut album by Quiet Accident.', memberCta='Explore Full Album ↗', featureUpcoming='UPCOMING DEBUT ALBUM', featureReleased='FEATURED ALBUM / DEBUT ALBUM', latest='Latest Single', missingTracks='The final tracklist will be added when confirmed.', video='Full Album Visualizer', watch='Watch on YouTube ↗'),
 'uk': dict(albums='Альбоми', singles='Сингли', catalogueIntro='Відкрий альбоми Quiet Accident — цілісні музичні подорожі крізь темне електронне звучання, глибокий бас, драйвові ритми та кінематографічну атмосферу нічних доріг.', upcoming='МАЙБУТНІЙ АЛЬБОМ', debut='ДЕБЮТНИЙ АЛЬБОМ', album='АЛЬБОМ', explore='Переглянути альбом ↗', tracklist='Список композицій', tracks='Композицій', duration='Тривалість', artist='Виконавець', format='Формат', formatAlbum='Альбом', releaseDate='Дата виходу', released='Дата виходу', soon='Незабаром', presave='Пресейв у Spotify', share='Поділитися альбомом ↗', home='Головна', releases='Релізи', breadcrumb='Навігаційний ланцюжок', membership='У складі альбому', upcomingMembership='У складі майбутнього альбому', memberText='Відкрий повний дебютний альбом Quiet Accident.', upcomingMemberText='Відкрий майбутній дебютний альбом Quiet Accident.', memberCta='Переглянути альбом ↗', featureUpcoming='МАЙБУТНІЙ ДЕБЮТНИЙ АЛЬБОМ', featureReleased='ДЕБЮТНИЙ АЛЬБОМ', latest='Останній сингл', missingTracks='Остаточний список композицій додамо після підтвердження.', video='Візуалізатор повного альбому', watch='Дивитися на YouTube ↗')
}

def e(value):
 return html.escape(str(value), quote=True)

def write(path, text):
 path.parent.mkdir(parents=True, exist_ok=True)
 if not path.exists() or path.read_text() != text:
  path.write_text(text)

def collection(root, name):
 path = root / 'assets/js' / (name + '.js')
 if not path.exists():
  return []
 match = re.search(r'window\.QA_' + name.upper() + r'\s*=\s*(\[.*\]);', path.read_text(), re.S)
 if not match:
  raise ValueError('Invalid data collection: ' + str(path))
 return json.loads(match[1])

def load_albums(root):
 albums = collection(root, 'albums')
 slugs = set()
 for a in albums:
  if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', a['slug']) or a['slug'] in slugs:
   raise ValueError('Invalid or duplicate album slug')
  slugs.add(a['slug'])
  if a['status'] not in ['upcoming', 'released']:
   raise ValueError('Use an explicit album status')
  date.fromisoformat(a['releaseDate'])
  for key in ['preSaveUrl', *[key for _, key in SERVICES]]:
   if a.get(key) and (urlparse(a[key]).scheme != 'https' or not urlparse(a[key]).netloc):
    raise ValueError('Invalid album service URL: ' + key)
  tracks = a.get('tracks', [])
  if [t['position'] for t in tracks] != list(range(1, len(tracks) + 1)):
   raise ValueError('Track order must be explicit, contiguous and unchanged')
  if tracks and a.get('trackCount') != len(tracks):
   raise ValueError('Confirmed track count does not match tracklist')
 if sum(bool(a.get('featured') and a.get('published')) for a in albums) > 1:
  raise ValueError('Select only one featured album')
 return albums

def route(a, lang):
 return ('/ua' if lang == 'uk' else '') + '/releases/' + a['slug'] + '/'

def album_id(a):
 return BASE + 'releases/' + a['slug'] + '/#album'

def human_date(value, lang):
 d = date.fromisoformat(value)
 months = ['січня','лютого','березня','квітня','травня','червня','липня','серпня','вересня','жовтня','листопада','грудня'] if lang == 'uk' else ['January','February','March','April','May','June','July','August','September','October','November','December']
 return f'{d.day} {months[d.month-1]} {d.year}'

def duration_label(value):
 match = re.fullmatch(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', value)
 if not match:
  raise ValueError('Invalid confirmed duration')
 hours, minutes, seconds = [int(x or 0) for x in match.groups()]
 return f'{hours}:{minutes:02}:{seconds:02}' if hours else f'{minutes}:{seconds:02}'

def graph(source):
 return json.loads(re.search(JSON_LD, source, re.S)[1])

def put_graph(source, data):
 return re.sub(JSON_LD, lambda _: '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '</script>', source, count=1, flags=re.S)

def image(a, lang, kind='album-cover', critical=False):
 alt = a['content'][lang]['artworkAlt']
 if not a.get('artwork'):
  return '<div class="artwork"><div class="art-placeholder"><small>QUIET ACCIDENT</small><strong>' + e(a['title']) + '</strong><small>' + UI[lang]['formatAlbum'] + '</small></div></div>'
 # PNG dimensions are available without adding a build dependency.
 import struct
 size = (CURRENT_ROOT / a['artwork']).read_bytes()[16:24]
 width, height = struct.unpack('>II', size)
 loading = ' fetchpriority="high"' if critical else ' loading="lazy"'
 return f'<img class="{kind}" src="/{e(a["artwork"])}" alt="{e(alt)}" width="{width}" height="{height}"{loading}>'

def facts(a, lang, full=False):
 t = UI[lang]
 entries = [(t['artist'], e(a['artist'])), (t['format'], t['formatAlbum'])] if full else []
 if a.get('trackCount'):
  entries.append((t['tracks'], e(a['trackCount'])))
 if a.get('duration'):
  entries.append((t['duration'], '<time datetime="' + e(a['duration']) + '">' + duration_label(a['duration']) + '</time>'))
 return '<dl class="release-facts">' + ''.join('<div><dt>' + k + '</dt><dd>' + v + '</dd></div>' for k, v in entries) + '</dl>' if entries else ''

def promo(a, lang, featured=False):
 t, c = UI[lang], a['content'][lang]
 upcoming = a['status'] == 'upcoming'
 label = ((t['featureUpcoming'] if a.get('debut') else t['upcoming']) + ' / ' + human_date(a['releaseDate'], lang).upper()) if featured and upcoming else (t['featureReleased'] if featured and a.get('debut') else ('FEATURED ALBUM' if lang=='en' else 'АЛЬБОМ') if featured else t['upcoming'] if upcoming else t['debut'] if a.get('debut') else t['album'])
 description = '<p class="album-tagline">' + e(c['featureTagline']) + '</p><p class="lede">' + e(c['featureDescription']) + '</p>' if featured else '<p class="date">' + e(a['artist']) + ' · ' + human_date(a['releaseDate'], lang) + '</p><p class="lede">' + e(c['cardDescription']) + '</p>'
 return '<article class="album-promo"><a class="album-art" href="' + route(a, lang) + '">' + image(a, lang, 'album-card-image') + '</a><div class="album-promo-copy"><p class="eyebrow red">' + e(label) + '</p><h' + ('2' if featured else '3') + '>' + e(a['title']) + '</h' + ('2' if featured else '3') + '>' + description + facts(a, lang) + '<a class="button" href="' + route(a, lang) + '">' + t['explore'] + '</a></div></article>'

def entity(a, lang):
 c = a['content'][lang]
 result = {'@type':'MusicAlbum', '@id':album_id(a), 'name':a['title'], 'description':c['hero'], 'url':BASE.rstrip('/') + route(a, lang), 'byArtist':{'@id':ARTIST}, 'genre':a.get('genre', []), 'datePublished':a['releaseDate'], 'albumReleaseType':'https://schema.org/AlbumRelease', 'creativeWorkStatus':'Upcoming' if a['status']=='upcoming' else 'Released', 'mainEntityOfPage':[{'@id':BASE+'releases/'+a['slug']+'/#page'}, {'@id':BASE+'ua/releases/'+a['slug']+'/#page'}], 'sameAs':[a[key] for _,key in SERVICES if a.get(key)]}
 if a.get('artwork'):
  result['image'] = BASE + a['artwork']
 if a.get('trackCount'):
  result['numTracks'] = a['trackCount']
 if a.get('tracks'):
  items = []
  for track in a['tracks']:
   item = {'@type':'MusicRecording', 'name':track['titleUk'] if lang=='uk' else track['title'], 'byArtist':{'@id':ARTIST}}
   if track.get('releaseSlug'):
    item['@id'] = BASE + 'releases/' + track['releaseSlug'] + '/#recording'
    item['url'] = BASE + ('ua/' if lang=='uk' else '') + 'releases/' + track['releaseSlug'] + '/'
   if track.get('duration'):
    item['duration'] = track['duration']
   items.append({'@type':'ListItem','position':track['position'],'item':item})
  result['track'] = {'@type':'ItemList','numberOfItems':len(items),'itemListElement':items}
 video = video_entity(a, lang)
 if video:
  result['subjectOf'] = video
 return result

def video_entity(a, lang):
 if not a.get('videoUrl'):
  return None
 parsed = urlparse(a['videoUrl'])
 video_id = parsed.path.lstrip('/') if parsed.hostname=='youtu.be' else parse_qs(parsed.query).get('v',[''])[0] if parsed.hostname in ['youtube.com','www.youtube.com'] else ''
 if not re.fullmatch(r'[A-Za-z0-9_-]{11}', video_id):
  raise ValueError('Invalid album visualizer URL')
 metadata = a.get('videoMetadata', {})
 if not all(metadata.get(k) for k in ['name','description','duration','uploadDate','thumbnailUrl']):
  raise ValueError('Album visualizer requires verified metadata')
 return dict(metadata, **{'@type':'VideoObject','@id':album_id(a).replace('#album','#video'),'embedUrl':'https://www.youtube-nocookie.com/embed/'+video_id,'about':{'@id':album_id(a)}})

def album_page(a, lang, shell):
 t, c = UI[lang], a['content'][lang]
 path = route(a, lang)
 description = c['descriptionUpcoming'] if a['status']=='upcoming' else c['descriptionReleased']
 prefix = '/ua' if lang=='uk' else ''
 breadcrumb = '<nav class="breadcrumb" aria-label="' + t['breadcrumb'] + '"><a href="' + prefix + '/">' + t['home'] + '</a><span aria-hidden="true"> / </span><a href="' + prefix + '/releases/">' + t['releases'] + '</a><span aria-hidden="true"> / </span><span aria-current="page">' + e(a['title']) + '</span></nav>'
 services = [(t['presave'], a['preSaveUrl'])] if a['status']=='upcoming' and a.get('preSaveUrl') else [(name,a[key]) for name,key in SERVICES if a.get(key)]
 streaming = '<h2 class="small-heading">' + e(c['listenHeading']) + '</h2>'
 if a['status']=='upcoming':
  streaming += '<p class="availability">' + e(c['preReleaseMessage']) + '</p><p class="eyebrow red">' + t['soon'] + '</p>'
 if services:
  streaming += '<div class="platforms" data-platforms>' + ''.join('<a class="platform" href="' + e(url) + '" target="_blank" rel="noopener noreferrer"><span>' + e(name) + '</span><span class="arrow" aria-hidden="true">↗</span><span class="sr-only">' + (' (відкриється в новій вкладці)' if lang=='uk' else ' (opens in a new tab)') + '</span></a>' for name,url in services) + '</div>'
 content = breadcrumb + '<article class="release-layout"><div class="artwork">' + image(a, lang, critical=True) + '</div><div class="release-copy"><p class="eyebrow red">Quiet Accident / ' + t['formatAlbum'] + '</p><h1>' + e(a['title']) + '</h1><p class="date">' + (t['releaseDate'] if a['status']=='upcoming' else t['released']) + ' <time datetime="' + a['releaseDate'] + '">' + human_date(a['releaseDate'],lang) + '</time></p><p class="lede">' + e(c['hero']) + '</p>' + streaming + facts(a,lang,True) + '<div class="release-tools"><button class="share" data-share>' + t['share'] + '</button><span class="status" role="status" aria-live="polite" data-share-status></span></div></div></article>'
 content += '<section class="album-tracklist" aria-labelledby="tracklist-heading"><h2 id="tracklist-heading">' + t['tracklist'] + '</h2>'
 if a.get('tracks'):
  content += '<ol class="album-tracks">'
  for track in a['tracks']:
   name = e(track['titleUk'] if lang=='uk' else track['title'])
   if track.get('releaseSlug'):
    name = '<a href="' + prefix + '/releases/' + track['releaseSlug'] + '/">' + name + '</a>'
   duration = '<time datetime="' + e(track['duration']) + '">' + duration_label(track['duration']) + '</time>' if track.get('duration') else ''
   content += '<li><span class="track-position" aria-hidden="true">' + str(track['position']) + '</span><span>' + name + '</span>' + duration + '</li>'
  content += '</ol>'
 else:
  content += '<p>' + t['missingTracks'] + '</p>'
 content += '</section><section class="release-editorial"><h2>' + e(c['aboutHeading']) + '</h2>' + ''.join('<p>'+e(p)+'</p>' for p in c['paragraphs']) + '</section>'
 video = video_entity(a,lang)
 if video:
  content += '<section class="release-video"><h2>' + t['video'] + '</h2><div class="video-frame"><iframe src="' + e(video['embedUrl']) + '" title="' + e(video['name']) + '" loading="lazy" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe></div></section>'
 content += '<section class="release-note"><p>Quiet Accident · ' + t['formatAlbum'] + ' · ' + human_date(a['releaseDate'],lang) + '<br>' + e(a['label']) + '</p><a class="text-link" href="' + prefix + '/releases/">' + e(c['related']) + ' ↗</a></section>'
 source = re.sub(r'<main\b.*?</main>',lambda _: '<main id="main" class="wrap">' + content + '</main>',shell, count=1,flags=re.S)
 source = re.sub(r' data-release="[^"]*"',' data-album="'+a['slug']+'"',source,count=1)
 source = re.sub(r'<title>.*?</title>',lambda _: '<title>'+e(c['title'])+'</title>',source,count=1,flags=re.S)
 values = {'description':description,'og:type':'music.album','og:title':c['title'],'og:description':description,'og:url':BASE.rstrip('/')+path,'og:image':BASE+a['artwork'] if a.get('artwork') else BASE+'assets/images/logo_sqr_small.png','og:image:alt':c['artworkAlt'],'og:locale':'uk_UA' if lang=='uk' else 'en_US','twitter:title':c['title'],'twitter:description':description,'twitter:image':BASE+a['artwork'] if a.get('artwork') else BASE+'assets/images/logo_sqr_small.png','twitter:image:alt':c['artworkAlt']}
 for key,value in values.items():
  source = re.sub(r'(<meta (?:name|property)="'+re.escape(key)+r'" content=")[^"]*(")',lambda m:m[1]+e(value)+m[2],source)
 source = re.sub(r'<link rel="(?:canonical|alternate)"[^>]*>\s*','',source)
 source = re.sub(r'<meta property="og:video(?::[^"]+)?"[^>]*>','',source)
 canonical = BASE.rstrip('/')+path
 annotations = '<link rel="canonical" href="'+canonical+'">' + ''.join('<link rel="alternate" hreflang="'+code+'" href="'+BASE+prefix2+'releases/'+a['slug']+'/">' for code,prefix2 in [('en',''),('uk','ua/'),('x-default','')])
 source = source.replace('</head>', annotations+'\n</head>',1)
 for code in ['en','uk']:
  target = route(a,code)
  source = re.sub(r'(<a href=")[^"]*(" lang="'+code+r'" hreflang="'+code+r'" data-language="'+code+'")',lambda m:m[1]+target+m[2],source)
 source = re.sub(r'<script defer src="/assets/js/albums.js[^\"]*"></script>','',source)
 source = source.replace('<script defer src="/assets/js/main.js','<script defer src="/assets/js/albums.js?v=1"></script><script defer src="/assets/js/main.js',1)
 data = graph(shell)
 shared = [copy.deepcopy(n) for n in data['@graph'] if n['@type'] in ['MusicGroup','WebSite']]
 shared += [entity(a,lang), {'@type':'WebPage','@id':canonical+'#page','url':canonical,'name':c['title'],'description':description,'inLanguage':lang,'about':{'@id':ARTIST},'mainEntity':{'@id':album_id(a)},'isPartOf':{'@id':BASE+'#website'},'breadcrumb':{'@id':canonical+'#breadcrumb'}}, {'@type':'BreadcrumbList','@id':canonical+'#breadcrumb','itemListElement':[{'@type':'ListItem','position':1,'name':t['home'],'item':BASE+('ua/' if lang=='uk' else '')},{'@type':'ListItem','position':2,'name':t['releases'],'item':BASE+('ua/' if lang=='uk' else '')+'releases/'},{'@type':'ListItem','position':3,'name':a['title'],'item':canonical}]}]
 if video:
  shared[-2]['hasPart'] = {'@id':video['@id']}
 return put_graph(source,{'@context':'https://schema.org','@graph':shared})

def build(root):
 global CURRENT_ROOT
 CURRENT_ROOT = Path(root)
 root = CURRENT_ROOT
 singles = collection(root,'releases')
 albums = load_albums(root)
 visible = sorted([a for a in albums if a.get('published')],key=lambda a:a['releaseDate'],reverse=True)
 singles_by_slug = {s['slug']:s for s in singles}
 for a in visible:
  if a['slug'] in singles_by_slug:
   raise ValueError('Album slug collides with existing single')
  for track in a.get('tracks',[]):
   if track.get('releaseSlug') and track['releaseSlug'] not in singles_by_slug:
    raise ValueError('Album links to unknown single')
 for lang in ['en','uk']:
  prefix = 'ua/' if lang=='uk' else ''
  # The existing localized release supplies shared navigation, footer and analytics.
  shell = (root/prefix/'releases'/singles[0]['slug']/'index.html').read_text()
  for a in visible:
   write(root/route(a,lang).lstrip('/')/'index.html',album_page(a,lang,shell))
  home_path = root/prefix/'index.html'
  home = home_path.read_text()
  home = re.sub(r'<!-- FEATURED-ALBUM:START -->.*?<!-- FEATURED-ALBUM:END -->','',home,flags=re.S)
  selected = next((a for a in visible if a.get('featured')),None)
  if selected:
   feature = '<!-- FEATURED-ALBUM:START --><section class="section wrap featured-album" aria-label="'+UI[lang]['albums']+'">'+promo(selected,lang,True)+'</section><!-- FEATURED-ALBUM:END -->'
   hero = re.search(r'<section class="hero wrap">.*?</section>',home,re.S)
   home = home[:hero.end()]+feature+home[hero.end():]
  home = home.replace('Latest release / Single','Latest Single').replace('Latest Single / Single','Latest Single').replace('Новий реліз / Сингл','Останній сингл').replace('Останній сингл / Сингл','Останній сингл')
  write(home_path,home)
  catalogue_path = root/prefix/'releases/index.html'
  source = catalogue_path.read_text()
  cards = re.findall(r'<a class="release-card".*?</a>',source,re.S)
  cards = [re.sub(r'<(/?)h2>',r'<\1h3>',card) for card in cards]
  body = '<section class="catalog">'
  if visible:
   body += '<div class="album-catalogue"><h2 class="catalog-group-title">'+UI[lang]['albums']+'</h2><p class="lede album-intro">'+UI[lang]['catalogueIntro']+'</p><div class="album-list">'+''.join(promo(a,lang) for a in visible)+'</div></div>'
  body += '<div class="singles-catalogue"><h2 class="catalog-group-title">'+UI[lang]['singles']+'</h2><div class="grid catalog-grid" data-release-grid>'+''.join(cards)+'</div></div></section>'
  source = re.sub(r'<section class="catalog"[^>]*>.*?</section>',lambda _:body,source,count=1,flags=re.S)
  data = graph(source)
  listing = next(n for n in data['@graph'] if n['@type']=='CollectionPage')['mainEntity']
  existing = [i for i in listing['itemListElement'] if i.get('item',{}).get('@type')!='MusicAlbum']
  listing['itemListElement'] = [{'@type':'ListItem','url':BASE.rstrip('/')+route(a,lang),'item':entity(a,lang)} for a in visible] + existing
  listing['numberOfItems'] = len(listing['itemListElement'])
  for index,item in enumerate(listing['itemListElement'],1):
   item['position'] = index
  source = put_graph(source,data)
  write(catalogue_path,source)
  for single in singles:
   path = root/prefix/'releases'/single['slug']/'index.html'
   source = path.read_text()
   source = re.sub(r'<section class="album-membership".*?</section>','',source,flags=re.S)
   members = [a for a in visible if any(t.get('releaseSlug')==single['slug'] for t in a.get('tracks',[]))]
   blocks = ''
   for a in members:
    t = UI[lang]
    upcoming = a['status']=='upcoming'
    blocks += '<section class="album-membership"><a class="album-thumb-link" href="'+route(a,lang)+'">'+image(a,lang,'album-thumb')+'</a><div><p class="eyebrow red">'+(t['upcomingMembership'] if upcoming else t['membership'])+'</p><h2>'+e(a['title'])+'</h2><p>'+((t['upcomingMemberText'] if upcoming else t['memberText']) if a.get('debut') else ('Discover the upcoming album by Quiet Accident.' if upcoming else 'Discover the complete album by Quiet Accident.') if lang=='en' else ('Відкрий майбутній альбом Quiet Accident.' if upcoming else 'Відкрий повний альбом Quiet Accident.'))+'</p><a class="text-link" href="'+route(a,lang)+'">'+t['memberCta']+'</a></div></section>'
   source = source.replace('<section class="release-note"',blocks+'<section class="release-note"',1)
   data = graph(source)
   recording = next(n for n in data['@graph'] if n['@type']=='MusicRecording')
   if members:
    recording['inAlbum'] = [{'@id':album_id(a)} for a in members]
   else:
    recording.pop('inAlbum',None)
   write(path,put_graph(source,data))
 build_album_index(root, visible)
 print(f'Generated {len(visible)} albums in EN/UA; featured album and singles remain independent.')

def build_album_index(root, visible):
 # The optional plain-text index remains useful even on a checkout without the older local generator.
 index = root/'llms.txt'
 if index.exists():
  text = re.sub(r'## Albums\n.*?(?=## Singles)','',index.read_text(),flags=re.S)
  if visible:
   lines = ['## Albums','']
   for a in visible:
    lines += ['- ['+a['title']+']('+BASE+'releases/'+a['slug']+'/): '+('upcoming ' if a['status']=='upcoming' else '')+('debut ' if a.get('debut') else '')+'album by Quiet Accident. Release date: '+a['releaseDate']+'.','  - [Українською]('+BASE+'ua/releases/'+a['slug']+'/)' ]
   text = text.replace('## Singles','\n'.join(lines)+'\n\n## Singles',1)
  write(index,text)


def seed_state(root):
 """Bootstrap ignored local hashes from the committed sitemap before a fresh build."""
 import hashlib
 import xml.etree.ElementTree as ET
 state = root/'scripts/.seo-state.json'
 sitemap = root/'sitemap.xml'
 if state.exists() or not sitemap.exists():
  return
 namespace = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
 previous = {}
 for node in ET.parse(sitemap).getroot():
  location = node.findtext(namespace+'loc')
  modified = node.findtext(namespace+'lastmod')
  if not location or not modified or not location.startswith(BASE):
   continue
  relative = location[len(BASE):]
  page = root/relative/'index.html'
  if page.exists():
   fingerprint = re.sub(r'(/assets/[^"\s?]+)\?v=[a-zA-Z0-9]+',r'\1',page.read_text())
   fingerprint = re.sub(r'\s+',' ',fingerprint).strip()
   previous[relative] = {'sha256':hashlib.sha256(fingerprint.encode()).hexdigest(),'lastmod':modified}
 write(state,json.dumps(previous,ensure_ascii=False,indent=2)+'\n')
