#!/usr/bin/env python3
"""Check album content, lifecycle, ordered tracklists and bidirectional single links."""
import html
import json
import re
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlparse
from album_support import load_albums, collection, album_id, route, graph, BASE

ROOT = Path(__file__).resolve().parent.parent
class Document(HTMLParser):
 def __init__(self):
  super().__init__();self.links=[];self.meta={};self.headings=[];self.frames=[];self.images=[]
 def handle_starttag(self,tag,attrs):
  attrs=dict(attrs)
  if tag=='a':self.links.append(attrs.get('href',''))
  if tag=='meta':self.meta[attrs.get('name',attrs.get('property'))]=attrs.get('content')
  if tag in ['h1','h2','h3']:self.headings.append(tag)
  if tag=='iframe':self.frames.append(attrs)
  if tag=='img':self.images.append(attrs)

def text(source):
 return ' '.join(html.unescape(re.sub('<[^>]*>',' ',source)).split())

albums=[a for a in load_albums(ROOT) if a.get('published')]
singles=collection(ROOT,'releases')
for lang in ['en','uk']:
 prefix='ua/' if lang=='uk' else ''
 home=(ROOT/prefix/'index.html').read_text()
 catalogue=(ROOT/prefix/'releases/index.html').read_text()
 featured=next((a for a in albums if a.get('featured')),None)
 if featured:
  assert home.index('class="hero wrap"') < home.index('class="section wrap featured-album"') < home.index('data-latest')
  assert route(featured,lang) in home
 assert len(re.findall(r'<a class="release-card"',home))==3
 assert len(re.findall(r'<a class="release-card"',catalogue))==len([s for s in singles if s.get('published')])
 catalogue_entity=next(n for n in graph(catalogue)['@graph'] if n['@type']=='CollectionPage')
 assert catalogue_entity['mainEntity']['numberOfItems']==len(albums)+len(singles)
 for a in albums:
  page=ROOT/route(a,lang).lstrip('/')/'index.html';source=page.read_text();doc=Document();doc.feed(source)
  assert doc.headings.count('h1')==1
  content=a['content'][lang]
  desc=content['descriptionUpcoming'] if a['status']=='upcoming' else content['descriptionReleased']
  assert doc.meta['description']==doc.meta['og:description']==doc.meta['twitter:description']==desc
  for paragraph in [content['hero'],*content['paragraphs']]:assert text(paragraph) in text(source)
  assert content['artworkAlt'] in [i.get('alt') for i in doc.images]
  album=next(n for n in graph(source)['@graph'] if n['@type']=='MusicAlbum')
  webpage=next(n for n in graph(source)['@graph'] if n['@type']=='WebPage')
  assert album['@id']==album_id(a) and album['byArtist']['@id']==BASE+'#artist'
  assert webpage['mainEntity']['@id']==album['@id'] and webpage['inLanguage']==lang
  assert album['albumReleaseType']=='https://schema.org/AlbumRelease'
  assert album.get('numTracks')==a.get('trackCount')
  assert 'duration' not in album  # MusicAlbum does not define this property; runtime stays visible in HTML.
  if a.get('duration'):assert 'datetime="'+a['duration']+'"' in source
  assert len(doc.frames)==bool(a.get('videoUrl'))
  if a['status']=='upcoming':
   assert content['preReleaseMessage'] in text(source)
   assert album['creativeWorkStatus']=='Upcoming'
   if a.get('preSaveUrl'):
    assert a['preSaveUrl'] in doc.links
    notice='Незабаром' if lang=='uk' else 'Coming Soon'
    assert '<p class="eyebrow red">'+notice+'</p><div class="platforms" data-platforms>' in source
  else:
   assert album['creativeWorkStatus']=='Released' and a.get('preSaveUrl') not in doc.links
  items=album.get('track',{}).get('itemListElement',[])
  assert [i['position'] for i in items]==[t['position'] for t in a.get('tracks',[])]
  for track,item in zip(a.get('tracks',[]),items):
   assert item['item']['name']==(track['titleUk'] if lang=='uk' else track['title'])
   assert item['item'].get('duration')==track.get('duration')
   if track.get('releaseSlug'):
    path='/'+prefix+'releases/'+track['releaseSlug']+'/'
    assert path in doc.links
    single=(ROOT/path.lstrip('/')/'index.html').read_text()
    recording=next(n for n in graph(single)['@graph'] if n['@type']=='MusicRecording')
    assert item['item']['@id']==recording['@id']
    assert {'@id':album['@id']} in recording['inAlbum'] and route(a,lang) in single
   else:
    assert '@id' not in item['item']
  # The source URL is permitted only as the explicitly approved Spotify pre-save.
  for target in doc.links:
   if urlparse(target).hostname=='distrokid.com':assert target==a.get('preSaveUrl')
print(f'PASS: {len(albums)} albums in EN/UA; exact copy, verified ordered tracks, streaming lifecycle, stable entities and single membership links.')
