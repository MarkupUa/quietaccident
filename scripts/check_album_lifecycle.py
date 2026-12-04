#!/usr/bin/env python3
"""Exercise optional album states in an isolated temporary copy, never production data."""
import copy
import json
import re
import shutil
import tempfile
from pathlib import Path
from album_support import build, collection, graph

ROOT=Path(__file__).resolve().parent.parent
with tempfile.TemporaryDirectory(prefix='quietaccident-album-regression-') as temp:
 root=Path(temp)
 shutil.copytree(ROOT,root,dirs_exist_ok=True,ignore=shutil.ignore_patterns('.git','__pycache__','.codex','.aws','node_modules'))
 data=root/'assets/js/albums.js'
 originals=collection(root,'albums')
 singles=collection(root,'releases')
 def save(albums):
  data.write_text('window.QA_ALBUMS = '+json.dumps(albums,ensure_ascii=False)+';\n')
 def assert_singles():
  for prefix in ['', 'ua/']:
   assert (root/prefix/'releases/index.html').read_text().count('class="release-card"')==len(singles)
   assert (root/prefix/'index.html').read_text().count('class="release-card"')==3
   for single in singles:assert (root/prefix/'releases'/single['slug']/'index.html').exists()
 save([]);build(root);assert_singles()
 assert 'featured-album' not in (root/'index.html').read_text()
 data.unlink();build(root);assert_singles()
 if originals:
  albums=copy.deepcopy(originals)
  album=albums[0];album['status']='released';album['spotifyUrl']='https://example.test/album/confirmed-test-fixture'
  save(albums);build(root);assert_singles()
  page=(root/'releases'/album['slug']/'index.html').read_text()
  assert 'href="'+album['spotifyUrl']+'"' in page
  assert 'href="'+album.get('preSaveUrl','never')+'"' not in page
  assert album['content']['en']['descriptionReleased'] in page
  assert '<iframe' not in page
  assert next(n for n in graph(page)['@graph'] if n['@type']=='MusicAlbum')['creativeWorkStatus']=='Released'
  # A second album can omit artwork, durations, links and confirmed tracks.
  second=copy.deepcopy(originals[0]);second.update(slug='regression-fixture',id='regression-fixture',title='Regression fixture',titleUk='Regression fixture',featured=False,debut=False,tracks=[],trackCount=None,duration=None,artwork=None,preSaveUrl='',videoUrl='')
  for key in ['spotifyUrl','appleMusicUrl','youtubeMusicUrl','amazonMusicUrl','tidalUrl','audiomackUrl','deezerUrl','itunesUrl']:second[key]=''
  for lang in ['en','uk']:second['content'][lang]['title']='Regression fixture ('+lang+')'
  save([*originals,second]);build(root);assert_singles()
  page=(root/'releases/regression-fixture/index.html').read_text()
  assert '<iframe' not in page and 'class="platform"' not in page
  assert 'class="art-placeholder"' in page
  assert (root/'index.html').read_text().count('featured-album')==1
  assert (root/'releases/index.html').read_text().count('class="album-promo"')==len(originals)+1
  second['featured']=True;save([*originals,second])
  try:build(root)
  except ValueError as exc:assert 'one featured album' in str(exc)
  else:raise AssertionError('Multiple featured albums must be rejected')
print('PASS: missing/empty album data, explicit release transition, partial services, multiple albums, optional tracks/artwork/video, one featured selection and independent singles.')
