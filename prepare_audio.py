"""Prepare original PC effects and the invincibility song for DS playback.
Requires ffmpeg with libopenmpt. Originals remain unchanged.
"""
from pathlib import Path
import subprocess,hashlib,json
root=Path(__file__).resolve().parent
out=root/'data/sounds/ds-pcm';out.mkdir(exist_ok=True)
manifest={}
for source in sorted((root/'data/sounds').glob('*.wav')):
    target=out/source.name
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(source),'-ac','1','-ar','22050']+(['-af','atempo=1.25'] if source.name=='herring.wav' else [])+['-c:a','pcm_s16le',str(target)],check=True)
    manifest[source.name]=dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),prepared_sha256=hashlib.sha256(target.read_bytes()).hexdigest())
    if source.name=='herring.wav':manifest[source.name]['tempo']=1.25
song=root/'data/music/SALCON.MOD'
target=root/'data/music/SALCON.pcm'
subprocess.run(['ffmpeg','-v','error','-y','-i',str(song),'-ac','1','-ar','22050','-af','volume=1.5','-f','s16le',str(target)],check=True)
(root/'data/pc-audio-prepared.json').write_text(json.dumps(dict(effects=manifest,star_source_sha256=hashlib.sha256(song.read_bytes()).hexdigest(),star_pcm_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),star_pcm_bytes=target.stat().st_size),indent=2)+'\n')
print('Prepared',len(manifest),'PC effects and',target.stat().st_size,'bytes of invincibility PCM.')
