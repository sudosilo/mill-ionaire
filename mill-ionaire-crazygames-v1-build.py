#!/usr/bin/env python3
# Mill-ionaire CrazyGames build.
# Reads the newest mill-ionaire-vN.html in this folder and writes
# mill-ionaire-crazygames-v1.zip with the CrazyGames ready game inside.
# Run: python3 mill-ionaire-crazygames-v1-build.py
import os, re, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_ZIP = os.path.join(HERE, 'mill-ionaire-crazygames-v1.zip')
OUT_HTML = os.path.join(HERE, 'mill-ionaire-crazygames-v1.html')

src = sorted(
    [f for f in os.listdir(HERE) if re.fullmatch(r'mill-ionaire-v\d+\.html', f)],
    key=lambda f: int(re.search(r'v(\d+)', f).group(1)))[-1]
html = open(os.path.join(HERE, src), encoding='utf-8').read()


def swap(old, new, count=1):
    global html
    found = html.count(old)
    if found < count:
        sys.exit('build stopped, could not find: ' + old[:80])
    html = html.replace(old, new)


# the creator seal carries the donate pill and outside links, CrazyGames does not allow those
start = html.find('<!-- =====================================================================\n       MOHAVE TECHNOLOGY GROUP // CREATOR SEAL')
end = html.find('<!-- ===================== END CREATOR SEAL ===================== -->')
if start < 0 or end < 0:
    sys.exit('build stopped, could not find the creator seal')
html = html[:start] + html[end + len('<!-- ===================== END CREATOR SEAL ===================== -->'):]

# the outside high score board asks for a tag and a link, both come out of this build
swap('<button class="wide" id="doneBtn" style="background:var(--blue)">I\'m done, submit my score</button>',
     '<button class="wide" id="doneBtn" style="display:none">I\'m done</button>')
swap('<button class="wide" id="boardBtn">high scores</button>',
     '<button class="wide" id="boardBtn" style="display:none">high scores</button>')
html = re.sub(r'<p>When you are done, open the menu and tap I\'m done to cash out\..*?</p>',
              '<p>Statistics in the menu opens the books on everything the shop has made and shipped. Your game saves on its own, so you can close it and pick up where you left off.</p>',
              html, count=1, flags=re.S)
swap("var SCORES_URL='https://2026-10-30-orange-scores.vercel.app'", "var SCORES_URL=''")

# new players land straight on the mill, the flashing getting started marker teaches the first steps
swap("  if(!G.seenHow) sheet('howSheet',true);", "  G.seenHow=true;")

# trademark names stay out of a portal build
swap('the kind of manual machine a Bridgeport is', 'the classic manual machine of every job shop')
html = re.sub(r'(?<![A-Za-z])Bridgeport(?=[ .,])', 'knee', html)

# no text selection, magnifier or long press menu on phones
swap('html,body{margin:0;padding:0;}',
     'html,body{margin:0;padding:0;}\nbody{-webkit-user-select:none;-moz-user-select:none;-ms-user-select:none;user-select:none;-webkit-touch-callout:none;}\ninput{-webkit-user-select:text;user-select:text;}')

# the caller's voice follows the mute button in this build
swap("    if(!SPEAK){ toast('this browser cannot speak, pass this order',true); return; }",
     "    if(G.sound===false){ toast('sound is off, the word is '+o.word.toLowerCase()); return; }\n    if(!SPEAK){ toast('this browser cannot speak, pass this order',true); return; }")

# saves go through the CrazyGames Data Module, so the game waits for the SDK before it boots
swap("<script>\n(function(){\n  var lim=", "<script>\nwindow.__millBoot=function(){\n  var lim=")
swap("    writeSave();\n  }\n})();\n</script>", "    writeSave();\n  }\n};\n</script>")
html = html.replace('localStorage.', 'cgStore().')
swap('</head>', '<script>\nfunction cgStore(){ try{ if(window.__cgReady&&window.CrazyGames&&window.CrazyGames.SDK&&window.CrazyGames.SDK.data) return window.CrazyGames.SDK.data; }catch(e){} return window.localStorage; }\n</script>\n</head>')

# CrazyGames SDK, loaded in the head and started once the game is up
swap('</head>', '<script src="https://sdk.crazygames.com/crazygames-sdk-v3.js"></script>\n</head>')

# menus pause gameplay for the SDK
swap("function sheet(id,open){ document.getElementById(id).classList.toggle('open',open); }",
     "function sheet(id,open){ document.getElementById(id).classList.toggle('open',open); if(window.cgPlay) window.cgPlay(!document.querySelector('.sheet.open')); }")

sdk_boot = r'''<script>
(function(){
  var sdk=null, playing=false;
  window.cgPlay=function(on){
    if(!sdk||on===playing) return;
    playing=on;
    try{ if(on) sdk.game.gameplayStart(); else sdk.game.gameplayStop(); }catch(e){}
  };
  function applyMute(s){
    var b=document.getElementById('soundBtn');
    if(!s||!b) return;
    var isOff=b.classList.contains('off');
    if(s.muteAudio&&!isOff) b.click();
    else if(!s.muteAudio&&isOff&&applyMute.forced) b.click();
    applyMute.forced=!!s.muteAudio;
  }
  var booted=false;
  function startGame(){ if(booted) return; booted=true; window.__millBoot(); }
  async function boot(){
    if(!window.CrazyGames||!window.CrazyGames.SDK){ startGame(); return; }
    try{
      await window.CrazyGames.SDK.init();
      sdk=window.CrazyGames.SDK;
      if(!booted) window.__cgReady=true;
      startGame();
      try{ sdk.game.loadingStop(); }catch(e){}
      try{ applyMute(sdk.game.settings); sdk.game.addSettingsChangeListener(applyMute); }catch(e){}
      window.cgPlay(!document.querySelector('.sheet.open'));
    }catch(e){ sdk=null; window.__cgReady=false; startGame(); }
  }
  setTimeout(function(){ if(!booted){ window.__cgReady=false; startGame(); } },8000);
  if(document.readyState==='complete') boot(); else window.addEventListener('load',boot);
})();
</script>
</body>'''
idx = html.rfind('</body>')
html = html[:idx] + sdk_boot + html[idx + len('</body>'):]

for bad in ['stripe.com', 'linkedin.com', 'github.com/sudosilo', 'pajamastan.vercel.app', 'orange-scores.vercel.app']:
    if bad in html:
        sys.exit('build stopped, still has ' + bad)

open(OUT_HTML, 'w', encoding='utf-8').write(html)
with zipfile.ZipFile(OUT_ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
    z.writestr('index.html', html)
print('built', OUT_ZIP, 'from', src, len(html), 'bytes')
