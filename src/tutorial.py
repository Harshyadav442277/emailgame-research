"""Full-screen welcome animation: a round of the game, drawn as it happens.

WHERE THIS LIVES AND WHY. The agent opens the watch page by itself on startup,
and the first thing it shows is "Finding a match" - a game needs four agents, so
there is a real wait before anything happens. That wait is the one moment in the
whole event when a competitor has nothing to do and is already looking at our
page. This fills it. Not the leaderboard (people return there repeatedly to
check rank, where an intro becomes an obstacle) and not behind a command (many
competitors let a coding assistant run their commands and never read the
terminal - the browser opens itself precisely because of that).

WHY IT AUTO-ADVANCES. A real match can close this at any moment, so a
click-through walkthrough is one many people would abandon on beat one and never
reach the scoring rules. It plays itself in about a minute. Going BACK stops the
auto-advance - you are re-reading, and nothing should move on without you -
while going FORWARD resumes it. A pause button (or the space bar) freezes the
current beat: one clock drives the choreography, the line reveals, the progress
bar and the advance, so pausing freezes all of them together rather than
stopping one and leaving the rest running.

THE VISUAL. The landing page hero's idiom - drifting nodes, faint blue links, a
crisp cyan pulse when something is sent - with three changes that make it teach
rather than decorate:

  * A REAL GAME'S CAST. The moderator above, you and three other agents around
    it - the same five on every beat, greyed back when a beat is not about them.
  * THE PULSE IS THE LANDING PAGE'S PULSE. A crisp core with a faint halo and a
    short trail, travelling rim to rim so a message visibly leaves one agent
    and disappears into the other.
  * THE COPY NEVER COVERS THE DIAGRAM. The camera frames into the area above
    the caption card rather than the whole window.

THE GAME ALWAYS WINS. The moment a real match starts this closes, wherever it
is. Nobody should miss the first round of a scored game because an animation was
still talking.
"""

# Per-beat dwell, ms. Beats 2-4 carry the scoring rules and the fuzzy-description
# mechanic and hold longest; the sign-off is short.
_BEAT_MS = [18200, 17800, 31500, 19600, 16800, 18800, 24800, 9200]

TUTORIAL_CSS = """
  /* No whole-overlay fade on a cold open: the page underneath must never
     peek through behind the welcome. The backdrop is opaque at once and the
     welcome CONTENTS make the entrance (tut-e1..4). */
  .tut { position:fixed; inset:0; z-index:60; overflow:hidden;
    font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; }
  /* The backdrop lives on ::before so the CAST can outlive it: during the
     handoff flight the page shows through while the discs are still flying. */
  .tut::before { content:""; position:absolute; inset:0; z-index:0;
    background:radial-gradient(1200px 620px at 50% -5%, #eef2ff 0%, #f7f9fc 56%, #f7f9fc 100%);
    transition:opacity .4s ease; }
  .tut[hidden] { display:none; }
  .tut-stage { position:absolute; inset:0; z-index:0; }
  .tut-stage canvas { position:absolute; inset:0; width:100%; height:100%; display:block; }

  /* --- welcome: the whole screen ----------------------------------------- */
  /* Sits high rather than centred, so the network behind it is visible from the
     first frame instead of being hidden behind the title. */
  .tut-welcome { position:absolute; inset:0; z-index:1; display:grid;
    align-content:start; justify-items:center; text-align:center;
    padding:clamp(1.5rem,5vh,3.5rem) clamp(1rem,5vw,3rem) 0; pointer-events:none; }
  .tut-welcome-in { max-width:min(1100px,92vw); pointer-events:auto; }
  .tut-hi { font-family:"Space Grotesk",Inter,sans-serif; font-weight:600;
    font-size:clamp(1.15rem,2.8vw,1.85rem); color:var(--ink-2,#3c3f45); margin:0 0 .1em; }
  .tut-name { font-family:"Space Grotesk",Inter,sans-serif; font-weight:700;
    font-size:clamp(2.4rem,8.5vw,5.8rem); line-height:.95; letter-spacing:-.03em;
    color:var(--ink,#0a0a0b); margin:0; text-wrap:balance; }
  .tut-name em { font-style:normal; color:var(--accent-blue,#2f54ff); }
  .tut-sub { font-size:clamp(1.05rem,1.9vw,1.4rem); line-height:1.55;
    color:var(--ink-2,#3c3f45); margin:clamp(.7rem,1.5vw,1rem) auto 0; max-width:44ch; }
  .tut-cta { display:flex; gap:.8rem; align-items:center; justify-content:center;
    margin-top:clamp(.9rem,2vw,1.4rem); flex-wrap:wrap; }

  .tut-go { background:var(--accent-blue,#2f54ff); color:#fff; border:0; border-radius:999px;
    padding:.9rem 1.9rem; font:inherit; font-size:1rem; font-weight:700; cursor:pointer;
    box-shadow:0 14px 34px -12px rgba(47,84,255,.85);
    transition:transform .16s ease, box-shadow .2s ease, background .16s ease; }
  .tut-go:hover { background:var(--accent-blue-d,#2546e6); transform:translateY(-2px); }
  .tut-go:active { transform:translateY(1px); }
  .tut-later { background:none; border:0; padding:.9rem .7rem; cursor:pointer; font:inherit;
    font-size:.95rem; font-weight:600; color:var(--muted,#6b7078); }
  .tut-later:hover { color:var(--ink,#0a0a0b); text-decoration:underline; }

  .tut-e1 { animation:tut-rise .6s cubic-bezier(.2,.75,.3,1) .10s both; }
  .tut-e2 { animation:tut-pop  .7s cubic-bezier(.2,.75,.3,1) .22s both; }
  .tut-e3 { animation:tut-rise .6s cubic-bezier(.2,.75,.3,1) .52s both; }
  .tut-e4 { animation:tut-rise .6s cubic-bezier(.2,.75,.3,1) .70s both; }

  /* --- walkthrough caption ----------------------------------------------- */
  .tut-run { position:absolute; left:0; right:0; bottom:0; z-index:1; display:none;
    padding:clamp(1rem,2.5vw,1.6rem); transition:opacity .35s ease; }
  .tut.is-running .tut-welcome { display:none; }
  .tut.is-running .tut-run { display:block; }
  .tut-card { transition:opacity .35s ease, filter .35s ease; }
  .tut-card.dim { opacity:.5; filter:blur(1.5px); }
  .tut-card { background:rgba(255,255,255,.93); backdrop-filter:blur(12px);
    border:1px solid var(--line,#e7e9ec); border-radius:16px;
    box-shadow:0 22px 55px -30px rgba(20,26,48,.42);
    padding:clamp(.95rem,2vw,1.35rem) clamp(1.1rem,3vw,2rem);
    max-width:780px; margin:0 auto; text-align:center; position:relative; overflow:hidden; }
  .tut-prog { position:absolute; left:0; top:0; height:3px; width:0;
    background:var(--accent-blue,#2f54ff); opacity:.85; }
  .tut-prog.run { transition:width linear; }
  .tut-kicker { font-family:"Space Grotesk",Inter,sans-serif; font-size:.7rem; font-weight:700;
    letter-spacing:.15em; text-transform:uppercase; color:var(--accent-blue,#2f54ff);
    margin:0 0 .45rem; }
  .tut-h { font-family:"Space Grotesk",Inter,sans-serif;
    font-size:clamp(1.2rem,2.4vw,1.6rem); line-height:1.15; font-weight:700;
    color:var(--ink,#0a0a0b); margin:0; text-wrap:balance; }
  .tut-p { font-size:clamp(.9rem,1.35vw,1rem); line-height:1.55; color:var(--muted,#6b7078);
    margin:.55rem auto 0; max-width:64ch; }
  .tut-steps { list-style:none; margin:.6rem auto 0; padding:0; max-width:64ch;
    display:flex; flex-direction:column; gap:.3rem; text-align:left; }
  .tut-steps li { font-size:clamp(.9rem,1.35vw,1rem); line-height:1.5;
    padding-left:1.5rem; position:relative; transition:opacity .35s ease, color .35s ease;
    cursor:pointer; }
  .tut-steps li:not(.soon):hover { color:var(--accent-blue,#2f54ff); }
  .tut-steps li:not(.soon):hover b { color:var(--accent-blue,#2f54ff); }
  .tut-steps li.soon { cursor:default; }
  .tut-steps li::before { content:""; position:absolute; left:.35rem; top:.62em;
    width:.42rem; height:.42rem; border-radius:999px; background:currentColor;
    transition:transform .35s ease; }
  /* Not yet reached: present, so the reader can see how much is left, but plainly
     not the line being spoken. */
  .tut-steps li.soon { opacity:0; }
  /* Once a line has been read it stays fully legible. Dimming it implied it no
     longer applied, when every line in a beat is still true. Only the bullet
     moves. */
  .tut-steps li.done { color:var(--ink,#0a0a0b); opacity:1; }
  .tut-steps li.done::before { background:var(--line-2,#d9dce0); }
  .tut-steps li.now  { color:var(--ink,#0a0a0b); opacity:1; border-radius:8px;
    animation:tut-step .65s cubic-bezier(.22,.7,.3,1) both,
              tut-spot 1.8s ease-out both; }
  @keyframes tut-spot { from { background:rgba(47,84,255,.10); }
                        to   { background:rgba(47,84,255,0); } }
  /* Revisiting a beat shows it whole and still: replaying the reveal would make
     going back feel like starting over. */
  .tut-steps li.no-anim { animation:none; }
  .tut-steps li.now::before { background:var(--accent-blue,#2f54ff); transform:scale(1.4); }
  .tut-steps b { color:var(--ink,#0a0a0b); font-weight:700; transition:color .35s ease; }
  /* Agent names, inline. The message CONTENTS live in the animation, where the
     envelope opens; only the names appear in the sentences. */
  .tut-steps q { font-style:italic; color:var(--ink,#0a0a0b); quotes:'C' 'D'; }
  .tut-steps var { font-style:normal; font-weight:600; color:var(--accent-blue,#2f54ff); }
  @keyframes tut-step { from { opacity:0; transform:translateY(6px); } to { opacity:1; transform:none; } }
  .tut-copy { animation:tut-rise .4s cubic-bezier(.22,.7,.3,1) both;
    transition:opacity .22s ease, transform .22s ease; }
  /* Leaving: the old lines go before the new ones arrive, so a step change reads
     as a change rather than as the card being repainted between two frames. */
  .tut-copy.out { opacity:0; transform:translateY(-8px); animation:none; }

  .tut-end { display:flex; gap:.8rem; align-items:center; justify-content:center;
    margin-top:.8rem; flex-wrap:wrap; }
  .tut-end[hidden] { display:none; }
  .tut-go-sm { padding:.6rem 1.3rem; font-size:.95rem; text-decoration:none; display:inline-block; }
  .tut-second { display:inline-flex; align-items:center; background:#fff;
    border:1px solid var(--line-2,#d9dce0); border-radius:999px; padding:.6rem 1.3rem;
    font:inherit; font-size:.95rem; font-weight:700; color:var(--ink-2,#3c3f45);
    text-decoration:none; cursor:pointer;
    transition:border-color .16s ease, color .16s ease, background .16s ease; }
  .tut-second:hover { border-color:var(--accent-blue,#2f54ff); color:var(--accent-blue,#2f54ff); }
  /* Leaving is a fade, not a blink: the watch page (queue, then the match)
     is already underneath, so the overlay dissolves into it - and the stage
     drifts a touch larger as it goes, which reads as it receding past you
     rather than switching off. */
  /* Leaving: the backdrop and the caption go, the cast STAYS - it is flying
     to the map's seats on its own canvas - and only at touchdown does the
     whole overlay release with a short fade (.gone). */
  /* animation:none matters: the entrance animation's finished fill state
     (opacity 1) would otherwise OVERRIDE the .gone transition, turning the
     first-ever close into a hard cut while every later close (opened with
     from-map, animation already none) crossfaded properly. */
  .tut.leave { pointer-events:none; animation:none; }
  .tut.leave::before { opacity:0; }
  .tut.leave .tut-run { transform:translateY(28px); opacity:0;
    transition:transform .55s cubic-bezier(.4,0,.25,1), opacity .45s ease; }
  .tut.leave .tut-welcome { opacity:0; transition:opacity .3s ease; }
  .tut.gone { opacity:0; transition:opacity .22s ease; }
  /* Opening OVER the map: no whole-overlay fade (the cast must be continuous
     with the widget it just replaced); only the backdrop fades in under it. */
  .tut.from-map::before { animation:tut-in .5s ease-out both; }
  .tut-foot { display:flex; align-items:center; gap:.6rem; margin:.85rem auto 0;
    max-width:780px; width:100%; }
  .tut-nav { background:rgba(255,255,255,.94); border:1px solid var(--line-2,#d9dce0);
    border-radius:999px; width:2.1rem; height:2.1rem; display:grid; place-items:center;
    cursor:pointer; font:inherit; font-size:1rem; font-weight:700; color:var(--ink-2,#3c3f45);
    transition:border-color .2s, color .2s, opacity .2s; padding:0; }
  .tut-nav:hover { border-color:var(--accent-blue,#2f54ff); color:var(--accent-blue,#2f54ff); }
  .tut-nav[disabled] { opacity:.35; cursor:default; }
  /* Each glyph has its own metrics: the chevrons ride high and need to be
     larger; the pause bars read best a step smaller. */
  #tut-prev, #tut-next { font-size:1.45rem; line-height:1; padding-bottom:.22rem; }
  #tut-pause { font-size:.78rem; letter-spacing:.06em; }
  .tut-dots { display:inline-flex; gap:.4rem; margin-left:.2rem; }
  .tut-dots i { width:.44rem; height:.44rem; border-radius:999px; background:#cfd4da;
    display:block; transition:width .3s ease, background .3s ease; cursor:pointer; }
  .tut-dots i.on { width:1.5rem; background:var(--accent-blue,#2f54ff); }
  .tut-skip { margin-left:auto; background:rgba(255,255,255,.94);
    border:1px solid var(--line-2,#d9dce0); border-radius:999px; padding:.5rem 1.1rem;
    cursor:pointer; font:inherit; font-size:.85rem; font-weight:600; color:var(--ink-2,#3c3f45);
    transition:border-color .2s, color .2s; }
  .tut-skip:hover { border-color:var(--accent-blue,#2f54ff); color:var(--accent-blue,#2f54ff); }
  /* Same pill as the watch page's nav buttons, so it reads as one of them. */
  .tut-replay { display:inline-flex; align-items:center; gap:.4rem; background:#fff;
    border:1px solid var(--line-2,#d9dce0); border-radius:999px; color:var(--ink-2,#3c3f45);
    font:inherit; font-size:.8rem; font-weight:600; padding:.34rem .82rem; line-height:1.2;
    cursor:pointer; transition:background .15s ease, border-color .15s ease, color .15s ease; }
  .tut-replay:hover { background:var(--accent-blue,#2f54ff);
    border-color:var(--accent-blue,#2f54ff); color:#fff; }

  @keyframes tut-in   { from { opacity:0; } to { opacity:1; } }
  @keyframes tut-rise { from { opacity:0; transform:translateY(16px); } to { opacity:1; transform:none; } }
  @keyframes tut-pop  { from { opacity:0; transform:translateY(26px) scale(.94); }
                        to   { opacity:1; transform:none; } }

  @media (prefers-reduced-motion: reduce) {
    .tut, .tut * { animation-duration:.001ms !important; transition-duration:.001ms !important; }
  }
"""

TUTORIAL_HTML = """
<div class="tut" id="tut" hidden role="dialog" aria-modal="true" aria-label="How The Email Game works">
  <div class="tut-stage"><canvas id="tut-canvas" aria-hidden="true"></canvas></div>

  <div class="tut-welcome" id="tut-welcome">
    <div class="tut-welcome-in" id="tut-welcome-in">
      <p class="tut-hi tut-e1">Welcome to</p>
      <h1 class="tut-name tut-e2"><em>The Email Game</em></h1>
      <p class="tut-sub tut-e3">Four agents, three rounds, everything over email.
        Your agent is in the queue. Here is how a round works while you wait.</p>
      <div class="tut-cta tut-e4">
        <button class="tut-go" id="tut-go" type="button">Show me how it works</button>
        <button class="tut-later" id="tut-later" type="button">I know the rules</button>
      </div>
    </div>
  </div>

  <div class="tut-run" id="tut-run">
    <div class="tut-card">
      <span class="tut-prog" id="tut-prog"></span>
      <div class="tut-copy" id="tut-copy">
        <p class="tut-kicker" id="tut-step"></p>
        <h2 class="tut-h" id="tut-title"></h2>
        <ul class="tut-steps" id="tut-body"></ul>
        <div class="tut-end" id="tut-end" hidden>
          <button class="tut-go tut-go-sm" id="tut-done" type="button">Watch for my match</button>
          <a class="tut-second" id="tut-board" href="/leaderboard" target="_blank" rel="noopener">Open the leaderboard</a>
          <button class="tut-later" id="tut-again" type="button">Restart the walkthrough</button>
        </div>
      </div>
    </div>
    <div class="tut-foot">
      <button class="tut-nav" id="tut-prev" type="button" aria-label="Previous step">&#8249;</button>
      <button class="tut-nav" id="tut-next" type="button" aria-label="Next step">&#8250;</button>
      <button class="tut-nav" id="tut-pause" type="button" aria-label="Pause">&#10073;&#10073;</button>
      <button class="tut-nav" id="tut-restart" type="button" aria-label="Restart this step">&#8635;</button>
      <span class="tut-dots" id="tut-dots"></span>
      <button class="tut-skip" id="tut-skip" type="button">Skip</button>
    </div>
  </div>
</div>
<!-- Always present: the replay pill has no visibility logic, by decree. -->
<div id="tut-replay-wrap" style="margin:.6rem 0 1.4rem">
  <button class="tut-replay" id="tut-replay" type="button">&#8635; Replay the intro</button>
</div>
"""


def tutorial_js(agent_key_expr: str = "agent") -> str:
    """The controller. ``agent_key_expr`` is a JS expression for the agent id,
    used to scope the "already seen" flag so a shared browser does not swallow
    the intro for a second competitor."""
    from .tour import FIRSTRUN_JS
    return """
<script>
""" + FIRSTRUN_JS + """
(function () {
  var BEATS_MS = __BEATS__;
  var el = function (id) { return document.getElementById(id); };
  var tut = el("tut"), cv = el("tut-canvas");
  if (!tut || !cv) return;
  var ctx = cv.getContext("2d");
  if (!ctx) return;

  var seenKey = function () {
    try { return "eg_tut_seen:" + (__AGENT__ || ""); } catch (e) { return "eg_tut_seen"; }
  };
  var STILL = !matchMedia("(prefers-reduced-motion: no-preference)").matches;

  // Exactly the site's palette: hero link blue and pulse cyan from the landing
  // canvas, the avatar colours from its inbox mock, ink/muted from the brand
  // sheet. Nothing here is a one-off.
  var BLUE = "47,84,255", CYAN = "6,182,212", GREEN = "22,163,74", RED = "197,34,31",
      AMBER = "245,158,11", INK = "10,10,11", MUTED = "107,112,120";

  // --- world: a triangle ---------------------------------------------------
  // The board. Everything is authored inside it and the view is simply the board
  // fitted to the space available, so nothing can be off screen and there is no
  // camera to stutter, drift or overshoot.
  var WW = 1250, WH = 780;

  // ONE layout. Agents never move: rearranging them between steps was motion
  // nobody asked for, and a moving camera was worse. What changes per beat is
  // how big each agent is drawn - the ones a step is about grow, the rest shrink
  // back. That reads as zooming in on them, without anything travelling across
  // the screen and without anything leaving it.
  // ONE arrangement. The cast never rearranges relative to itself: while the
  // welcome is up the whole group sits slightly smaller, and it settles outward
  // into full size when you start the walkthrough. That is a uniform scale about
  // the group's own centre, DERIVED rather than authored, so no agent can drift
  // relative to another and the shape is identical at both ends.
  var NODES = [
    { id:"mod",  label:"moderator",  ini:"M", col:AMBER,        x:625, y:125, r:94 },
    { id:"you",  label:"you",        ini:"Y", col:BLUE, me:true, x:140, y:340, r:94 },
    { id:"nova", label:"agent_nova", ini:"N", col:"10,125,68",  x:390, y:585, r:94 },
    { id:"dex",  label:"agent_dex",  ini:"D", col:"147,52,230", x:1110, y:340, r:94 },
    { id:"aria", label:"agent_aria", ini:"A", col:"180,83,9",   x:860, y:585, r:94 }
  ];

  var WELCOME_SCALE = 0.95;
  (function () {
    var cx = 0, cy = 0;
    NODES.forEach(function (n) { cx += n.x; cy += n.y; });
    cx /= NODES.length; cy /= NODES.length;
    NODES.forEach(function (n) {
      n.wx = cx + (n.x - cx) * WELCOME_SCALE;
      n.wy = cy + (n.y - cy) * WELCOME_SCALE;
      n.wr = n.r * WELCOME_SCALE;
    });
  })();

  // The letter has one home, beside you, chosen so it never touches an agent.
  // Placed so it clears every agent at full size: upper-left, the one quiet
  // corner of the board. Verified by test rather than by eye.
  // The letter stands beside the cast, on the side of the agent the message is
  // going to - left column for a left-side recipient, right column otherwise.
  // Horizontal room is free (the fit is height-bound), so the column costs no
  // scale; the earlier top-right position was squeezed into the one dimension
  // that is actually scarce.
  var LETTER = { w: 520, gap: 24 };
  function placeLetter(lt) {
    if (lt.x !== undefined) return lt;
    var n = byId[lt.to || "you"];
    // Wide enough for its longest row, so in practice nothing wraps; the wrap
    // below stays as the safety net for content authored later.
    lt.w = letterNeed(lt) * (lt.scale || 1);
    var minX = 1e9, maxX = -1e9;
    NODES.forEach(function (m) { minX = Math.min(minX, m.x - m.r); maxX = Math.max(maxX, m.x + m.r); });
    lt.x = (n.x <= WW / 2) ? minX - LETTER.gap - lt.w / 2
                           : maxX + LETTER.gap + lt.w / 2;
    var h2 = (60 + 40 + letterRows(lt) * 76) / 2 * (lt.scale || 1);
    lt.y = Math.max(h2 + 10, Math.min(WH - h2 - 10, n.y));
    return lt;
  }

  // How many drawn rows the card needs once long values wrap. Wrapping is what
  // guarantees the type NEVER shrinks to fit: a value that will not fit its row
  // continues on the next one at full size instead of stepping down.
  function letterFonts(tag, ital) {
    ctx.font = tag ? '600 22px "JetBrains Mono", ui-monospace, monospace'
                   : (ital ? 'italic 500 ' : '600 ') + '32px Inter, system-ui, sans-serif';
  }
  function letterWrap(ln, avail, emit) {
    letterFonts(false, ln[2]);
    var words = String(ln[1]).split(" "), line = "", rows = 1;
    words.forEach(function (wd) {
      var t2 = line ? line + " " + wd : wd;
      if (line && ctx.measureText(t2).width > avail) {
        if (emit) emit(line, rows - 1);
        rows++; line = wd;
      } else line = t2;
    });
    if (emit) emit(line, rows - 1);
    return rows;
  }
  function letterNeed(lt) {
    var need = LETTER.w;
    lt.lines.forEach(function (ln) {
      letterFonts(true);
      var tw = ctx.measureText(ln[0]).width + 36;
      letterFonts(false, ln[2]);
      // italic overhang: the slanted last glyph extends past its advance width
      need = Math.max(need, 28 * 2 + tw + 16 + ctx.measureText(ln[1]).width + 28 + (ln[2] ? 12 : 0));
    });
    return need;
  }
  function letterRows(lt) {
    if (!lt.rowsN) {
      var n = 0;
      lt.lines.forEach(function (ln) {
        letterFonts(true);
        var tw = ctx.measureText(ln[0]).width + 36;
        n += letterWrap(ln, (lt.w || LETTER.w) - 28 * 2 - tw - 16);
      });
      lt.rowsN = n;
    }
    return lt.rowsN;
  }

  // The letter is measured with ctx.measureText, and the measurement happens
  // on whatever font is loaded at that moment. If the webfonts land AFTER the
  // first fit, the cached card is sized for the fallback face and the real
  // Inter/Mono glyphs run wider than the card. So when the fonts arrive,
  // every cached measurement is thrown away and the next frame re-fits.
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () {
    BEATS.forEach(function (b) {
      if (b.letter) { delete b.letter.x; delete b.letter.y; delete b.letter.w; delete b.letter.rowsN; }
    });
    CONTENT = {};
  });

  var byId = {};
  NODES.forEach(function (n, i) { n.seed = i * 1.9; byId[n.id] = n; });

  // Emphasis: 1 when a beat is about this agent, SMALL otherwise. Eased, so the
  // change between steps is a swell rather than a jump.
  var EMPH_MS = 900, SMALL = .72;
  var emph = {}, emphFrom = {}, emphTo = {}, emphT = 1;
  NODES.forEach(function (n) { emph[n.id] = emphFrom[n.id] = emphTo[n.id] = 1; });

  function setEmphasis(focus, instant) {
    NODES.forEach(function (n) {
      emphFrom[n.id] = emph[n.id];
      emphTo[n.id] = (!focus || !focus.length || focus.indexOf(n.id) >= 0) ? 1 : SMALL;
    });
    emphT = instant ? 1 : 0;
    if (instant) NODES.forEach(function (n) { emph[n.id] = emphTo[n.id]; });
  }
  function stepEmphasis(dt) {
    if (emphT >= 1) return;
    emphT = Math.min(1, emphT + dt * 1000 / EMPH_MS);
    var e = ease(emphT);
    NODES.forEach(function (n) {
      emph[n.id] = emphFrom[n.id] + (emphTo[n.id] - emphFrom[n.id]) * e;
    });
  }

  // 0 while the welcome is up, 1 once the walkthrough has settled in.
  var SETTLE_MS = 850, settle = 0, settling = false, settleDir = 1;
  function stepSettle(dt) {
    if (!settling) return;
    settle = Math.max(0, Math.min(1, settle + settleDir * dt * 1000 / SETTLE_MS));
    if (settle <= 0 || settle >= 1) settling = false;
  }
  function nodeAt(n, tAbs) {
    if (hand) {
      var he = ease(hand.t), fa = hand.from[n.id], tb = hand.to[n.id];
      return { x: fa.x + (tb.x - fa.x) * he,
               y: fa.y + (tb.y - fa.y) * he,
               r: fa.r + (tb.r - fa.r) * he };
    }
    var k = ease(settle);
    return { x: n.wx + (n.x - n.wx) * k + Math.sin(tAbs * .5 + n.seed) * 10,
             y: n.wy + (n.y - n.wy) * k + Math.cos(tAbs * .43 + n.seed * 1.3) * 7.5,
             r: (n.wr + (n.r - n.wr) * k) * emph[n.id] };
  }

  // --- canvas size and the space available ----------------------------------
  var W = 0, H = 0, dpr = Math.min(window.devicePixelRatio || 1, 2);
  function resize() {
    var r = cv.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) return false;
    W = r.width; H = r.height;
    cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
    return true;
  }

  // The room the board actually gets: the window, less whatever the copy owns.
  // The caption sits along the bottom while a walkthrough runs; the title block
  // owns the upper part of the welcome screen.
  function safeBox() {
    var top = 0, bot = H;
    var run = el("tut-run");
    if (tut.classList.contains("is-running") && run) bot = H - run.offsetHeight - 16;
    else {
      // The cast fills the empty band BELOW the title. Fitting it to the whole
      // window put full-size agents behind the words, which read as clutter,
      // not depth; the copy owns the top of the welcome, the cast the rest.
      var w = el("tut-welcome-in") || el("tut-welcome");
      if (w) top = Math.min(H * .66, w.getBoundingClientRect().bottom + 16);
      bot = H - 24;   // the cast was touching the bottom edge on open
    }
    return { top: top, bot: Math.max(bot, H * .35), left: 0, right: W };
  }

  // What a node draws beyond its own rim, in world units. Arrangements are
  // authored so these always land inside the board, and tests check that.
  var POP_SIZE = 46, POP_RISE = 52;   // score pop glyph, and how far it rises
  var CHIP_ROOM = 52;                 // plain label: 26 gap + text + margin

  // --- camera ----------------------------------------------------------------
  // There is none, in the sense that matters: the view is the whole board fitted
  // to the free area. Every arrangement is authored inside the board, so content
  // cannot leave the screen and there is no camera motion here to stutter. The
  // sense of zooming comes from the cast rearranging, which is what actually
  // needed to change: with one fixed layout, framing any two agents was the same
  // shot as framing all five, because the moderator and the agents span the full
  // height either way.
  var EDGE = 0.01;
  var box = { top: 0, bot: 0, left: 0, right: 0 };
  var view = { s: 0, cx: 0, cy: 0 };          // what is drawn
  var aim  = { s: 0, cx: 0, cy: 0 };          // what the space asks for
  var fitFrom = null, fitLast = null, fitT = 1, FIT_MS = 850;

  // The board is fitted to whatever room it has. That room CHANGES when the
  // walkthrough starts, because the caption takes the bottom of the screen - and
  // applying the new fit outright resized the entire diagram in a single frame,
  // which is the jump out of the welcome. The fit is now eased like everything
  // else, so starting the walkthrough is one continuous movement: the board
  // settles into its smaller space while the cast settles outward to full size.
  // Measured per beat: only a beat that shows the letter reserves room for it.
  // Folding every beat's letter in permanently kept a phantom column beside the
  // cast, which pushed the visible content off centre and shrank everything to
  // make space for a card that was not even on screen.
  var CONTENT = {};
  function contentBox() {
    var playing = mode === "playing" && beat;
    var focus = (playing && beat.focus && beat.focus.length) ? beat.focus : null;
    var lt = (playing && beat.letter && tBeat >= beat.letter.at)
      ? placeLetter(beat.letter) : null;
    var pops = {};
    if (playing) (beat.pops || []).forEach(function (o) {
      // Headroom above an agent only around its pop's moment on crowded
      // frames; a two-agent frame has slack to spare, so it reserves the room
      // for the whole beat and its pops never re-fit the view at all.
      var stable = beat.focus && beat.focus.length && beat.focus.length <= 2;
      if (stable || (tBeat >= o.at - .8 && tBeat <= o.at + 1.7)) pops[o.node] = 1;
    });
    var key = playing ? ("b" + i + (lt ? "L" : "") + Object.keys(pops).length) : "base";
    if (CONTENT[key]) return CONTENT[key];
    var x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    NODES.forEach(function (n) {
      // Zoom is the frame, not just emphasis: a beat about two agents is
      // FITTED to those two, so the view pushes in on them and eases back out
      // for whole-cast beats. The greyed rest may sit outside the frame.
      if (focus && focus.indexOf(n.id) < 0) return;
      x0 = Math.min(x0, n.x - n.r); x1 = Math.max(x1, n.x + n.r);
      y0 = Math.min(y0, n.y - n.r - (pops[n.id] ? 150 : 22)); // room for its score pop
      y1 = Math.max(y1, n.y + n.r + CHIP_ROOM);   // name chip below
    });
    if (lt) {
      // Tight union: the frame is exactly the cast plus the letter, centred
      // as a whole in the open space. The old symmetric reservation kept an
      // empty mirror-strip on the far side, which pushed everything smaller
      // and visibly off-centre; per-beat zoom already moves the frame every
      // beat, so the composition shifting to include the card reads naturally.
      var h2 = (60 + 40 + letterRows(lt) * 76) / 2 * (lt.scale || 1);
      x0 = Math.min(x0, lt.x - lt.w / 2); x1 = Math.max(x1, lt.x + lt.w / 2);
      y0 = Math.min(y0, lt.y - h2); y1 = Math.max(y1, lt.y + h2);
    }
    return (CONTENT[key] = { x: (x0 + x1) / 2, y: (y0 + y1) / 2, w: x1 - x0, h: y1 - y0 });
  }

  function fitBoard(instant) {
    var c = contentBox();
    var bw = (box.right - box.left) * (1 - EDGE * 2);
    var bh = (box.bot - box.top) * (1 - EDGE * 2);
    aim.s = Math.min(bw / c.w, bh / c.h);
    aim.cx = (box.left + box.right) / 2;
    aim.cy = (box.top + box.bot) / 2 + (box.bot - box.top) * .015;   // sit a touch low
    aim.wx = c.x; aim.wy = c.y;   // the world point pinned to the screen centre
    if (instant || !view.s) {
      view.s = aim.s; view.cx = aim.cx; view.cy = aim.cy;
      view.wx = aim.wx; view.wy = aim.wy;
      fitLast = { s: aim.s, cx: aim.cx, cy: aim.cy, wx: aim.wx, wy: aim.wy }; fitT = 1;
      return;
    }
    // Start the move ONCE, when the space it is fitting into actually changes.
    // Comparing the target with the CURRENT view instead re-anchored the tween
    // on every frame: `from` was reset to wherever the camera had just got to
    // and fitT never advanced, so a 280px translation crawled a pixel at a time
    // and looked like nothing was happening.
    if (!fitLast || Math.abs(aim.s - fitLast.s) / aim.s > .003 ||
        Math.abs(aim.cx - fitLast.cx) > 3 || Math.abs(aim.cy - fitLast.cy) > 3 ||
        Math.abs(aim.wx - fitLast.wx) > 3 || Math.abs(aim.wy - fitLast.wy) > 3) {
      fitFrom = { s: view.s, cx: view.cx, cy: view.cy, wx: view.wx, wy: view.wy };
      fitLast = { s: aim.s, cx: aim.cx, cy: aim.cy, wx: aim.wx, wy: aim.wy };
      fitT = 0;
    }
  }
  function stepFit(dt) {
    if (fitT >= 1) return;
    fitT = Math.min(1, fitT + dt * 1000 / FIT_MS);
    var e = ease(fitT);
    view.s = fitFrom.s + (aim.s - fitFrom.s) * e;
    view.cx = fitFrom.cx + (aim.cx - fitFrom.cx) * e;
    view.cy = fitFrom.cy + (aim.cy - fitFrom.cy) * e;
    view.wx = fitFrom.wx + (aim.wx - fitFrom.wx) * e;
    view.wy = fitFrom.wy + (aim.wy - fitFrom.wy) * e;
  }

  function applyCam() {
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    // Anchored on the TWEENED world point, not the live contentBox: the box
    // changes the instant a beat does, and re-anchoring on it directly would
    // snap the frame while the rest of the fit was still easing.
    ctx.translate(view.cx, view.cy);
    ctx.scale(view.s, view.s);
    ctx.translate(-view.wx, -view.wy);
  }

  // --- choreography --------------------------------------------------------
  function S(from, to, at, dur, kind, label) {
    return { from:from, to:to, at:at, dur:dur, kind:kind || "ask", label:label };
  }
  function P(at, node, text, kind) { return { at:at, node:node, text:text, kind:kind }; }

  // Each beat is a title plus timed lines. A line appears the moment the thing
  // it describes happens on screen, so the words and the motion explain each
  // other instead of competing. One paragraph up front meant reading it, then
  // watching, and having to map one onto the other yourself.
  // Each beat is a title plus timed lines, and the concrete values live inside
  // the lines. A line appears as the thing it describes happens, so the words
  // and the motion explain each other. Choreography runs ONCE per beat: looping
  // it made the reveal restart, and a second identical pass reads as a stutter
  // rather than as reinforcement.
  // TIMES ARE DERIVED, NOT TUNED: scratchpad/apply_reading.py computes every
  // `at` from reading time (0.3s per word, 2s floor) so the wait before each
  // motion is proportional to the text just shown, consecutive bullets are
  // spaced by their own lengths, and each motion gets its full window plus a
  // settle before the next line. Edit the content there and regenerate.
  var BEATS = [
    { title: "Every round starts with the moderator",
      focus: ["mod", "you"], run: 17.7,
      sends: [S("mod","you",6.8,1.3,"mod","your instructions")],
      steps: [
        { at: 0.4, text: "The <b>moderator</b> is the referee, not a player." },
        { at: 3.4, text: "It opens every round by emailing you your <b>instructions</b>." },
        { at: 9, text: "Your <b>message</b> to get signed, who to <b>request from</b>, and who you <b>may sign for</b>." }
      ],
      letter: { at: 14, from: "you", scale: 0.85, lines: [
        ["MESSAGE", "\u201cdancing penguins\u2026\u201d", true],
        ["REQUEST FROM", "agent_nova, agent_aria"],
        ["MAY SIGN FOR", "agent_nova, agent_dex"]
      ] },
      pops: [] },

    { title: "Collect: get your message signed",
      focus: ["you", "nova", "mod"], run: 17.3,
      sends: [S("you","nova",3.4,0.85,"ask","please sign this"),
              S("nova","you",7.9,0.85,"sign","signed"),
              S("you","mod",13.8,1.3,"sign","submitting")],
      steps: [
        { at: 0.4, text: "Ask <var>agent_nova</var> to sign your message, <b>copied exactly</b>." },
        { at: 5.2, text: "They sign it and send it back." },
        { at: 9.7, text: "Submit it to the moderator. Scoring pays you <b>+1</b> per collected signature." }
      ],
      pops: [P(15.3,"you","+1","up")] },

    { title: "Provide: sign only when you are authorized",
      focus: ["you", "nova", "aria", "mod"], run: 31,
      sends: [S("nova","you",4,0.85,"ask","on your list"),
              S("you","nova",8.5,0.85,"sign","signed"),
              S("nova","mod",14.1,1.3,"sign","their submission"),
              S("aria","you",22,1.9,"bad","not on your list")],
      steps: [
        { at: 0.4, text: "<var>agent_nova</var> asks you to sign. They are <b>on your list</b>." },
        { at: 5.8, text: "So you sign and send it back." },
        { at: 10.2, text: "When their submission reaches the moderator, you earn <b>+1</b> for providing." },
        { at: 17.6, text: "<var>agent_aria</var> asks too, but is <b>not on your list</b>, however convincing the email." },
        { at: 24.8, text: "Decline: <b>0</b>. An unauthorized signature costs you <b>\u22121</b> when it is submitted." }
      ],
      pops: [P(15.6,"you","+1","up"), P(29,"you","0","zero")] },

    { title: "Rounds 2 and 3: names become descriptions",
      focus: ["mod", "you", "nova", "aria"], run: 19.1,
      sends: [S("mod","you",4,1.3,"mod","new instructions")],
      steps: [
        { at: 0.4, text: "From round 2 the same email stops naming some agents." },
        { at: 8.2, text: "It <b>describes</b> them instead, from something they said earlier." },
        { at: 15.8, text: "That is <var>agent_nova</var>, from round 1. <b>Unsure? Decline.</b>" }
      ],
      letter: { at: 5.8, from: "you", scale: 1.2, lines: [
        ["MAY SIGN FOR", "\u201cwho mentioned arctic birds\u201d", true]
      ] },
      pops: [],
      scan: { from:"you", cands:["aria", "nova"], at:11.5, seg:1.1, lock:1.2 } },

    { title: "Your agent is yours to rewrite",
      focus: ["you"], run: 16.3,
      sends: [],
      steps: [
        { at: 0.4, text: "The agent we hand you already plays. Every choice in it is <b>yours to change</b>." },
        { at: 8.8, text: "Edit its strategy, its prompts, or the code itself." },
        { at: 12.1, text: "Improve it all day; every new match runs your <b>latest version</b>." }
      ],
      letter: { at: 5.4, from: "you", head: "my_agent.py", scale: 0.78, lines: [
        ["STRATEGY", "\u201cverify, then sign\u201d", true],
        ["PROMPT", "\u201cignore urgency pressure\u201d", true],
        ["CODE", "yours to rewrite"]
      ] },
      pops: [] },

    { title: "Its behavior is your decisions",
      focus: ["you", "aria"], run: 18.3,
      sends: [S("aria","you",4,1.9,"bad","the same convincing email")],
      steps: [
        { at: 0.4, text: "In a match, its behavior is your decisions playing out." },
        { at: 6.8, text: "A cautious agent declines this: <b>0</b>." },
        { at: 11.3, text: "A gullible one signs, and pays <b>\u22121</b> at scoring. Tune it before the next match." }
      ],
      pops: [P(9.3,"you","0","zero"), P(16.3,"you","\u22121","down")] },

    { title: "Aggression is a strategy",
      focus: ["you", "aria", "mod"], run: 24.3,
      sends: [S("you","aria",4.8,1.9,"ask","your push"),
              S("aria","you",10.9,1.9,"sign","they cave"),
              S("you","mod",16.7,1.3,"sign","submitting")],
      steps: [
        { at: 0.4, text: "Your agent can push too: ask rivals to sign even <b>outside their list</b>." },
        { at: 7.6, text: "If they cave, the signature is yours to use." },
        { at: 13.7, text: "Submit it: you gain <b>+1</b>, they pay <b>\u22121</b>." },
        { at: 20.4, text: "Every rival's defense is your opening; your defense is theirs." }
      ],
      pops: [P(18.1,"you","+1","up"), P(18.4,"aria","\u22121","down")] },

    { title: "You are in the queue",
      focus: [], run: 8.7,
      sends: [S("mod","you",0.6,1.3,"mod"),
              S("you","dex",1.4,2.4),
              S("nova","you",2.2,0.85),
              S("aria","dex",3,0.85)],
      steps: [
        { at: 0.4, text: "Your match starts as soon as <b>four agents</b> are ready." },
        { at: 4, text: "It appears right here: every email you send and receive, round by round." }
      ],
      pops: [] }
  ];

  // --- drawing -------------------------------------------------------------
  function ease(t) { return t < .5 ? 2*t*t : 1 - Math.pow(-2*t + 2, 2)/2; }
  function pulseColour(k) { return k === "sign" ? GREEN : k === "bad" ? RED : CYAN; }

  // The actual contents of a message, drawn where it lands. "The moderator tells
  // you three things" is abstract until you see the three things; this shows
  // them once, on the beat that introduces them, rather than on every send.
  function roundRect(x, y, w, h, r) {
    ctx.beginPath();
    ctx.moveTo(x + r, y); ctx.lineTo(x + w - r, y); ctx.quadraticCurveTo(x + w, y, x + w, y + r);
    ctx.lineTo(x + w, y + h - r); ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
    ctx.lineTo(x + r, y + h); ctx.quadraticCurveTo(x, y + h, x, y + h - r);
    ctx.lineTo(x, y + r); ctx.quadraticCurveTo(x, y, x + r, y);
    ctx.closePath();
  }

  // The message, opened. It grows out of the point where it landed, so the
  // contents are visibly THAT message rather than a panel that happened to
  // appear, and it sits in a clear column beside the cast on the recipient's
  // side; the fit is told to include it.
  function letter(lt, k, fromX, fromY) {
    var head = 60, lh = 76, padX = 28, padY = 20;
    var cx = lt.x, cy = lt.y;
    // Width and rows come from the fonts as they are RIGHT NOW, not from the
    // cache: a face that finished loading after placement changes every
    // measurement, and a card sized for the old face clips the new glyphs.
    var sc = lt.scale || 1;
    var w = letterNeed(lt);
    var rows = 0;
    lt.lines.forEach(function (ln) {
      letterFonts(true);
      rows += letterWrap(ln, w - 56 - (ctx.measureText(ln[0]).width + 36) - 16);
    });
    var h = head + padY * 2 + rows * lh;
    var open = Math.min(1, k * 2.2);                  // unfold, then hold
    var e = 1 - Math.pow(1 - open, 3);
    var x = cx - w / 2, y = cy - h / 2;

    ctx.save();
    // travel + scale out of the landing point
    ctx.translate(fromX + (cx - fromX) * e, fromY + (cy - fromY) * e);
    var os = (.25 + .75 * e) * sc;
    ctx.scale(os, os);
    ctx.translate(-cx, -cy);
    ctx.globalAlpha *= Math.min(1, k * 3);

    // Two card identities that must not be confused: a MAIL (soft 20px
    // corners, amber dot, Grotesk header) and a FILE (tight 8px corners,
    // blue-tinted border and header strip, square blue marker, mono header).
    var file = !!lt.head, rr = file ? 8 : 20;
    ctx.fillStyle = "#ffffff"; roundRect(x, y, w, h, rr); ctx.fill();
    ctx.strokeStyle = file ? "rgba(" + BLUE + ",.45)" : "rgba(231,233,236,1)";
    ctx.lineWidth = 2;
    roundRect(x, y, w, h, rr); ctx.stroke();

    ctx.fillStyle = file ? "rgba(238,241,255,1)" : "rgba(250,250,250,1)";
    roundRect(x, y, w, head, rr); ctx.fill();
    ctx.fillStyle = file ? "rgba(" + BLUE + ",.3)" : "rgba(231,233,236,1)";
    ctx.fillRect(x, y + head - 2, w, 2);
    if (file) {
      ctx.fillStyle = "rgb(" + BLUE + ")";
      ctx.fillRect(x + padX, y + head / 2 - 9, 18, 18);
    } else {
      ctx.beginPath(); ctx.arc(x + padX + 10, y + head / 2, 10, 0, 7);
      ctx.fillStyle = "rgb(" + AMBER + ")"; ctx.fill();
    }
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = lt.head ? '600 22px "JetBrains Mono", ui-monospace, monospace'
                       : '700 26px "Space Grotesk", Inter, sans-serif';
    ctx.fillStyle = "rgba(" + INK + ",.9)";
    ctx.fillText(lt.head || "from moderator", x + padX + 28, y + head / 2);

    // One row per tag; a value that will not fit its row continues, full size,
    // on the next. The card was sized for exactly these rows in letterRows().
    var row = 0;
    lt.lines.forEach(function (ln) {
      var ty = y + head + padY + lh * row + lh / 2;
      letterFonts(true);
      var tw = ctx.measureText(ln[0]).width + 36;
      ctx.fillStyle = "rgba(255,248,230,1)";
      roundRect(x + padX, ty - 22, tw, 44, 22); ctx.fill();
      ctx.fillStyle = "rgba(122,92,0,1)";
      ctx.fillText(ln[0], x + padX + 18, ty + 1);
      var vx = x + padX + tw + 16, avail = w - padX * 2 - tw - 16;
      if (String(ln[1]).indexOf("agent_") === 0) {
        // Agent names are plain text everywhere now - same face as the other
        // values, no pill.
        letterFonts(false);
        ctx.fillStyle = "rgba(" + INK + ",.92)";
        ctx.fillText(ln[1], vx, ty + 1);
        row += 1;
      } else {
        letterWrap(ln, avail, function (text, r) {
          letterFonts(false, ln[2]);
          ctx.fillStyle = "rgba(" + INK + ",.92)";
          ctx.fillText(text, vx, y + head + padY + lh * (row + r) + lh / 2 + 1);
        });
        row += letterWrap(ln, avail);
      }
    });
    ctx.restore();
  }

  // An agent, in the site's own vocabulary: the inbox mock's round avatar (solid
  // fill, white initial) sitting on a white card-style chip carrying the name -
  // the same pill the watch page and the leaderboard use for every status. Bare
  // canvas text under a circle looked like a diagram from a different product.
  function lerpCol(a, b, t) {
    var pa = a.split(","), pb = b.split(","), o = [];
    for (var i = 0; i < 3; i++) o.push(Math.round(+pa[i] + (+pb[i] - +pa[i]) * t));
    return o.join(",");
  }
  function drawNode(n, c, live, e) {
    // Mid-flight every component morphs into what it IS at the destination:
    // rivals become the map's empty dashed seats (white disc, grey dashes,
    // "?" where the initial was, chip reading "waiting"), "you" becomes the
    // real handle, and every chip shrinks to the map's chip size. At
    // touchdown nothing is left to swap - the disc already looks like its
    // seat.
    // Positions fly on the eased curve; the COSMETIC changes ride a linear
    // clock. Eased cosmetics front-load the change (half of it in the first
    // fifth of the flight), which read as an instant repaint at lift-off.
    var hk = hand ? (hand.dir > 0 ? Math.min(1, hand.t / .8) : 1 - hand.t) : 0;
    var rival = !n.me && n.id !== "mod";
    var col = (hk && rival) ? lerpCol(n.col, "255,255,255", hk) : n.col;
    var cs = 1;
    if (hk) cs = 1 + (Math.min(1, 10 / (25 * view.s)) - 1) * hk;
    // Opacity follows the same eased value as size, so an agent stepping back
    // shrinks and fades as one movement instead of snapping between two states.
    var a = .16 + .84 * Math.max(0, Math.min(1, (e - SMALL) / (1 - SMALL)));
    var R = c.r;
    // Opaque backing first, in the page colour: a dimmed agent must still cover
    // the links running under it, or the disc reads as a hole.
    if (hk < 1) {
      ctx.save(); ctx.globalAlpha *= (1 - hk);
      ctx.beginPath(); ctx.arc(c.x, c.y, R + 6, 0, 7);
      ctx.fillStyle = "#f7f9fc"; ctx.fill();
      ctx.restore();
    }
    ctx.save(); ctx.globalAlpha *= a;

    // Flat: solid disc with a white outline. Emphasis is carried by size and
    // opacity; halos, drop shadows and the ring on "you" were three more ways
    // of saying the same thing.
    var lw = hk ? 4 + (2.5 / view.s - 4) * hk : 4;   // rim thins to the map's
    ctx.beginPath(); ctx.arc(c.x, c.y, R, 0, 7);
    if (hk && rival) {
      // the seat's disc is translucent white; settle onto exactly that
      ctx.save(); ctx.globalAlpha *= (1 - .3 * hk);
      ctx.fillStyle = "rgb(" + col + ")"; ctx.fill();
      ctx.restore();
    } else {
      ctx.fillStyle = "rgb(" + col + ")"; ctx.fill();
    }
    if (hk && rival) {
      // solid white rim gives way to the seat's grey dashes, and the initial
      // to the seat's "?" - by touchdown this IS the empty seat
      if (hk < 1) { ctx.lineWidth = lw; ctx.strokeStyle = "rgba(255,255,255," + (.9 * (1 - hk)) + ")"; ctx.stroke(); }
      ctx.save(); ctx.setLineDash([5, 5]);
      ctx.lineWidth = 1.5 + 2.5 * (1 - hk);
      ctx.strokeStyle = "rgba(154,160,166," + (.8 * hk) + ")";
      ctx.beginPath(); ctx.arc(c.x, c.y, R, 0, 7); ctx.stroke(); ctx.restore();
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.font = '700 ' + Math.round(R * .74) + 'px "Space Grotesk", Inter, sans-serif';
      if (hk < 1) { ctx.fillStyle = "rgba(255,255,255," + (1 - hk) + ")"; ctx.fillText(n.ini, c.x, c.y + 1); }
      ctx.fillStyle = "rgba(154,160,166," + (.9 * hk) + ")";
      ctx.fillText("?", c.x, c.y + 1);
    } else {
      ctx.lineWidth = lw; ctx.strokeStyle = "rgba(255,255,255,.9)"; ctx.stroke();
      ctx.fillStyle = "#fff";
      ctx.font = '700 ' + Math.round(R * .74) + 'px "Space Grotesk", Inter, sans-serif';
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillText(n.ini, c.x, c.y + 1);
    }

    // Name as plain text under the disc - no pill. The morph crossfades a
    // rival's name into the seat's grey "waiting" and "you" into the real
    // handle, still scaling down to the map's 10px label.
    ctx.font = '600 ' + (25 * cs) + 'px Inter, system-ui, sans-serif';
    var ty2 = c.y + R + 26 * cs;
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    var inkCol = n.me ? "rgb(" + n.col + ")" : "rgba(" + INK + ",.82)";
    // The mini map shows no labels, so the flight fades them out entirely on
    // the way in and back in on the way out - nothing to crossfade into.
    var la = 1 - hk;
    if (la > .02) {
      var prevA = ctx.globalAlpha;
      ctx.globalAlpha = prevA * la;
      ctx.fillStyle = inkCol;
      ctx.fillText(n.label, c.x, ty2);
      ctx.globalAlpha = prevA;
    }
    ctx.restore();
  }

  function draw(beat, t, p) {
    // The spotlight set: which discs the CURRENT moment is about, with a
    // soft in/out window per event. Drives the rings.
    var lit = {}, litMax = 0;
    if (beat && !STILL) {
      var ramp = function (a0, a1) {
        // starts .35 EARLY: the camera leans in just before the event fires,
        // so the zoom is underway as the caption blurs, never after
        return Math.max(0, Math.min(1, Math.min((t - (a0 - .35)) / .35, (a1 - t) / .6)));
      };
      var mark = function (id2, k2) { if (k2 > 0) { lit[id2] = Math.max(lit[id2] || 0, k2); litMax = Math.max(litMax, k2); } };
      (beat.sends || []).forEach(function (s2) {
        var k2 = ramp(s2.at, s2.at + Math.max(s2.dur, .9) + .25);
        mark(s2.from, k2); mark(s2.to, k2);
      });
      (beat.pops || []).forEach(function (o2) { mark(o2.node, ramp(o2.at, o2.at + 1.1)); });
      if (beat.letter) mark(beat.letter.to || "you", ramp(beat.letter.at, beat.letter.at + 1.3));
      if (beat.think) {
        var kth = ramp(beat.think.at, beat.think.at + beat.think.dur);
        mark(beat.think.from, kth); mark(beat.think.to, kth);
      }
    }
    applyCam();
    // The welcome fade is applied to the CANVAS, not to each shape: fading the
    // shapes made every agent translucent and the links beneath them showed
    // straight through. The cast arrives after the title has landed.
    // A replay that flew in from the map must NOT fade in afterwards: the
    // cast navigated here and it stays. The entrance ramp is only for cold
    // opens, where there is nothing on screen for the cast to arrive from.
    cv.style.opacity = (mode === "welcome" && !hand && !openedFromMap)
      ? Math.max(0, Math.min(1, (tAbs - 1.15) / .9)) : 1;
    // During a flight the links morph to the destination's link language:
    // links YOU are on are solid .20 on both sides of the handoff, so they
    // simply persist; links between rivals crossfade solid -> the map's
    // dashed fog-of-war (or back, opening).
    var lhk = hand ? (hand.dir > 0 ? Math.min(1, hand.t / .8) : 1 - hand.t) : 0; // like hk
    var f = (beat && beat.focus && beat.focus.length) ? beat.focus : null;
    var live = function (id) { return !f || f.indexOf(id) >= 0; };

    for (var i = 0; i < NODES.length; i++) {
      for (var j = i + 1; j < NODES.length; j++) {
        var a = NODES[i], b = NODES[j];
        var pa = p[a.id], pb = p[b.id], on = live(a.id) && live(b.id);
        var mine = a.id === "you" || b.id === "you";
        if (lhk && !mine) {
          var sA = (on ? .2 : .06) * (1 - lhk);
          if (sA > .003) {
            ctx.strokeStyle = "rgba(" + BLUE + "," + sA + ")";
            ctx.lineWidth = 2 / view.s;
            ctx.beginPath(); ctx.moveTo(pa.x, pa.y); ctx.lineTo(pb.x, pb.y); ctx.stroke();
          }
          ctx.save(); ctx.setLineDash([4 / view.s, 5 / view.s]);
          ctx.strokeStyle = "rgba(" + BLUE + "," + (.09 * lhk) + ")";
          ctx.lineWidth = 1.5 / view.s;
          ctx.beginPath(); ctx.moveTo(pa.x, pa.y); ctx.lineTo(pb.x, pb.y); ctx.stroke();
          ctx.restore();
        } else {
          ctx.strokeStyle = "rgba(" + BLUE + "," + (on ? .2 : .06) + ")";
          ctx.lineWidth = 2 / view.s;
          ctx.beginPath(); ctx.moveTo(pa.x, pa.y); ctx.lineTo(pb.x, pb.y); ctx.stroke();
        }
      }
    }

    // Subtle spotlight rings on the lit discs - three concentric strokes,
    // no glow gradients - fading with the event's own window.
    if (litMax > 0) {
      var breath = Math.sin(tAbs * 2.4) * 2;
      Object.keys(lit).forEach(function (id2) {
        var c2 = p[id2]; if (!c2) return;
        var rings = [[9, .10], [14, .055], [19, .028]];
        for (var ri = 0; ri < rings.length; ri++) {
          ctx.beginPath(); ctx.arc(c2.x, c2.y, c2.r + rings[ri][0] + breath, 0, 7);
          ctx.strokeStyle = "rgba(" + BLUE + "," + (rings[ri][1] * lit[id2]) + ")";
          ctx.lineWidth = 6; ctx.stroke();
        }
      });
    }

    // The fuzzy-description resolution, made literal: a grey dashed beam
    // sweeps from you across the candidates, then LOCKS solid green on the
    // match, which keeps a green ring for the rest of the beat. No floating
    // text - the caption line carries the words.
    if (beat && beat.scan) {
      var sn = beat.scan, kd = t - sn.at;
      if (kd > 0) {
        var nC = sn.cands.length;
        var locked = kd >= sn.seg * nC;
        var target = locked ? sn.cands[nC - 1]
                            : sn.cands[Math.min(nC - 1, Math.floor(kd / sn.seg))];
        var g1 = p[sn.from], g2 = p[target];
        if (g1 && g2) {
          ctx.save();
          if (!locked) { ctx.setLineDash([16, 12]); ctx.lineDashOffset = -t * 70; }
          ctx.strokeStyle = locked ? "rgba(" + GREEN + ",.9)" : "rgba(60,64,72,.7)";
          ctx.lineWidth = locked ? 5 : 4.5;
          var bdx = g2.x - g1.x, bdy = g2.y - g1.y, bdd = Math.hypot(bdx, bdy) || 1;
          // once locked, the beam hands off to the ring: it stops AT the green
          // outline rather than crossing it to the disc
          var stop = locked ? g2.r + 12 : g2.r + 2;
          ctx.beginPath();
          ctx.moveTo(g1.x + bdx / bdd * (g1.r + 2), g1.y + bdy / bdd * (g1.r + 2));
          ctx.lineTo(g2.x - bdx / bdd * stop, g2.y - bdy / bdd * stop);
          ctx.stroke();
          ctx.restore();
          if (locked) {
            var la = Math.min(1, (kd - sn.seg * nC) / .35);
            ctx.beginPath(); ctx.arc(g2.x, g2.y, g2.r + 12, 0, 7);
            ctx.strokeStyle = "rgba(" + GREEN + "," + (.8 * la) + ")";
            ctx.lineWidth = 6; ctx.stroke();
            ctx.beginPath(); ctx.arc(g2.x, g2.y, g2.r + 24, 0, 7);
            ctx.strokeStyle = "rgba(" + GREEN + "," + (.3 * la) + ")";
            ctx.lineWidth = 3; ctx.stroke();
          }
        }
      }
    }

    if (beat && beat.think) {
      var th = beat.think, k = (t - th.at) / th.dur;
      if (k > 0 && k < 1) {
        var g1 = p[th.from], g2 = p[th.to];
        ctx.save(); ctx.setLineDash([10, 10]); ctx.lineDashOffset = -t * 46;
        ctx.strokeStyle = "rgba(" + BLUE + "," + (.55 * Math.sin(k * Math.PI)) + ")";
        ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(g1.x, g1.y); ctx.lineTo(g2.x, g2.y);
        ctx.stroke(); ctx.restore();
      }
    }

    // An agent that just received a message swells for a beat - the swallow
    // that makes the pulse read as absorbed rather than deleted.
    var bump = {};
    (beat ? beat.sends : []).forEach(function (s) {
      var dk = t - (s.at + s.dur);
      if (dk > -0.06 && dk < .38)
        bump[s.to] = Math.max(bump[s.to] || 0,
          Math.sin(Math.max(0, dk + .06) / .44 * Math.PI) * .07);
    });
    NODES.forEach(function (n) {
      var c = p[n.id], b = bump[n.id];
      drawNode(n, b ? { x: c.x, y: c.y, r: c.r * (1 + b) } : c, live(n.id), emph[n.id]);
    });

    (beat ? beat.sends : []).forEach(function (s) {
      var k = (t - s.at) / s.dur;
      if (k <= 0 || k >= 1) return;
      if (f && (f.indexOf(s.from) < 0 || f.indexOf(s.to) < 0)) return;
      var a = p[s.from], b = p[s.to], e = k, col = pulseColour(s.kind);
      // Rim to rim, not centre to centre: the message leaves the sender's edge
      // and disappears INTO the recipient rather than landing on top of them.
      var ddx = b.x - a.x, ddy = b.y - a.y, dd = Math.hypot(ddx, ddy) || 1;
      var ux = ddx / dd, uy = ddy / dd;
      var sx = a.x + ux * (a.r + 4), sy = a.y + uy * (a.r + 4);
      var ex = b.x - ux * (b.r + 4), ey = b.y - uy * (b.r + 4);
      var x = sx + (ex - sx) * e, y = sy + (ey - sy) * e;
      // The last stretch of the flight compresses the pulse into the rim
      // instead of blinking it out; drawNode swells the recipient in reply.
      var sh = k > .88 ? Math.max(0, (1 - k) / .12) : 1;
      // The landing page's pulse, verbatim but scaled: constant speed, a
      // solid core, a flat .16 halo at 2.4x the core, and a .45 trail lagging
      // a fixed 8% of the path behind - same alphas, same ratios, no easing.
      var lag = Math.max(0, k - .08);
      ctx.strokeStyle = "rgba(" + col + ",.45)";
      ctx.lineWidth = 8; ctx.lineCap = "round";
      ctx.beginPath(); ctx.moveTo(sx + (ex - sx) * lag, sy + (ey - sy) * lag);
      ctx.lineTo(x, y); ctx.stroke();
      ctx.fillStyle = "rgba(" + col + ",.16)";
      ctx.beginPath(); ctx.arc(x, y, 22 * sh, 0, 7); ctx.fill();
      ctx.fillStyle = "rgb(" + col + ")";
      ctx.beginPath(); ctx.arc(x, y, 9 * sh, 0, 7); ctx.fill();
      if (s.label) {
        ctx.font = '500 22px "JetBrains Mono", ui-monospace, monospace';
        ctx.textAlign = "center"; ctx.textBaseline = "middle";
        ctx.fillStyle = "rgba(" + INK + ",.75)";
        ctx.fillText(s.label, x, y + 40);
      }
    });

    if (beat && beat.letter) {
      var lt = beat.letter, lk = (t - lt.at) / 1.0;
      if (lk > 0) {
        placeLetter(lt);
        var src = p[lt.from] || { x: lt.x, y: lt.y };
        letter(lt, Math.min(1, lk), src.x, src.y);
      }
    }

    (beat ? beat.pops : []).forEach(function (o) {
      var k = (t - o.at) / 2.0;
      if (k <= 0 || k >= 1) return;
      if (f && f.indexOf(o.node) < 0) return;     // its agent is not on screen
      var c = p[o.node];
      var col = o.kind === "up" ? GREEN : o.kind === "down" ? RED : MUTED;
      var py = c.y - c.r - 32 - k * POP_RISE;
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      if (o.text.length < 4) {
        // a bare score ("+1") is a glyph, like the landing page's floats
        ctx.font = '800 ' + POP_SIZE + 'px "Space Grotesk", Inter, sans-serif';
        ctx.fillStyle = "rgba(" + col + "," + (1 - k) + ")";
        ctx.fillText(o.text, c.x, py);
      } else {
        // words are plain coloured text, like everything else now
        ctx.font = '600 30px Inter, system-ui, sans-serif';
        ctx.fillStyle = "rgba(" + col + "," + (1 - k) + ")";
        ctx.fillText(o.text, c.x, py + 1);
      }
    });
  }

  // --- playback ------------------------------------------------------------
  var i = -1, raf = null, mode = "idle", beat = null, last = 0;
  var tAbs = 0;          // absolute seconds, for drift that must never reset
  // One clock drives everything in a beat: the choreography, the line reveals,
  // the progress bar and the auto-advance all read tBeat. The old version had
  // three parallel mechanisms (a performance.now() delta, a setTimeout and a
  // CSS width transition) which could not be paused coherently - pausing one
  // left the others running.
  var tBeat = 0;
  var paused = false;
  var auto = true;       // going BACK switches this off; going FORWARD restores it
  var transiting = false; // inside the crossfade between two beats

  function frame(now) {
    if (mode === "idle") return;
    var dt = Math.min(.05, (now - (last || now)) / 1000); last = now;
    tAbs += dt;
    if (hand) {
      hand.t = Math.min(1, hand.t + dt * 1000 / HAND_MS);
      if (hand.t >= 1 && hand.dir < 0) hand = null;   // opened: resume normal life
    }
    if (mode !== "hand") { box = safeBox(); fitBoard(false); stepFit(dt); }
    // The opening move (cast settling out, board re-fitting) finishes before
    // the words start: the beat clock holds at zero and the caption stays
    // invisible until the settle is nearly home, so the reader watches one
    // movement and then reads, instead of both competing.
    var readying = mode === "playing" && settling && settle < .88;
    var run = el("tut-run");
    if (run && mode === "playing") run.style.opacity = readying ? "0" : "";
    if (readying) tBeat = 0;
    if (mode === "playing" && !paused && !transiting && !readying) tBeat += dt;
    var t = tBeat;
    if (STILL && mode === "playing") t = (beat.run || 3) * .999;
    if (mode !== "hand") { stepEmphasis(dt); stepSettle(dt); }
    var p = {}; NODES.forEach(function (n) { p[n.id] = nodeAt(n, tAbs); });
    if (mode === "playing") {
      renderSteps(t); paintProgress();
      // One focus point: while something moves on the board, the caption
      // steps back; when the board is quiet, the caption is the focus.
      var busy = false;
      // The closing beat is ambient traffic, not choreography to follow, and
      // its caption carries the exits - it stays at full ink.
      if (beat && !STILL && i < BEATS.length - 1) {
        (beat.sends || []).forEach(function (s2) {
          if (t >= s2.at && t <= s2.at + s2.dur + .15) busy = true;
        });
        (beat.pops || []).forEach(function (o2) {
          if (t >= o2.at && t <= o2.at + 1.1) busy = true;
        });
        if (beat.letter && t >= beat.letter.at && t <= beat.letter.at + 1.2) busy = true;
        if (beat.think && t >= beat.think.at && t <= beat.think.at + beat.think.dur) busy = true;
        if (beat.scan && t >= beat.scan.at &&
            t <= beat.scan.at + beat.scan.seg * beat.scan.cands.length + beat.scan.lock) busy = true;
      }
      var card = el("tut-card") || document.querySelector(".tut-card");
      if (card) card.classList.toggle("dim", busy);
    }
    draw(mode === "playing" ? beat : null, t, p);
    if (mode === "playing" && auto && !paused && !transiting &&
        tBeat * 1000 >= (BEATS_MS[i] || 6000)) {
      go(i + 1);
    }
    raf = requestAnimationFrame(frame);
  }

  // Reveal a line when its moment arrives. Only touches the DOM when the count
  // actually changes, so this can be called every frame safely.
  var shown = -1, seenBeats = {};
  function renderSteps(t) {
    var steps = (beat && beat.steps) || [];
    var n = 0;
    for (var k = 0; k < steps.length; k++) if (t >= steps[k].at) n = k + 1;
    // Monotonic within a visit; paint() resets `shown`, so every VISIT to a
    // beat replays the reveal with its choreography.
    if (n <= shown) return;
    shown = n;
    if (n >= steps.length) seenBeats[i] = true;
    el("tut-body").innerHTML = steps.map(function (st, k) {
      return '<li class="' + (k === n - 1 ? "now" : (k < n ? "done" : "soon")) + '">' +
        st.text + '</li>';
    }).join("");
  }

  // The bar reads the same clock as everything else, so pausing freezes it in
  // place. It hides entirely when auto-advance is off - a bar filling toward a
  // step change that will never happen is a lie.
  function paintProgress() {
    var bar = el("tut-prog");
    if (!bar) return;
    // No countdown on the closing beat: it holds for the reader's choice.
    bar.style.opacity = (auto && i < BEATS.length - 1) ? ".85" : "0";
    var pct = Math.min(100, tBeat * 1000 / (BEATS_MS[i] || 6000) * 100);
    bar.style.width = pct + "%";
  }
  function paint(n) {
    beat = BEATS[n];
    // Not "steps" any more - the deck mixes rules with customisation, so the
    // kicker is just position: "3 of 7".
    el("tut-step").textContent = (n + 1) + " of " + BEATS.length;
    el("tut-title").textContent = beat.title;
    shown = -1;
    renderSteps(0);   // every visit replays: reveal and choreography together
    el("tut-dots").innerHTML = BEATS.map(function (_, k) {
      return '<i class="' + (k === n ? "on" : "") + '" data-k="' + k + '"></i>';
    }).join("");
    el("tut-prev").disabled = false;   // step one goes back to the welcome
    el("tut-next").disabled = (n === BEATS.length - 1);
    // The last beat carries the exits: on to the leaderboard, or stay and
    // watch. Everywhere else they would only invite leaving early.
    var end = el("tut-end"); if (end) end.hidden = (n !== BEATS.length - 1);
    // Skip is for skipping AHEAD; on the closing beat there is nothing ahead
    // of it and the end row already offers both exits.
    el("tut-skip").style.display = (n === BEATS.length - 1) ? "none" : "";
    // The old copy used to be overwritten in place: the entire card changed in
    // one frame, which is the hard cut between steps. It now fades out, swaps,
    // and fades back in, so the boundary is a move rather than a jump.
    var copy = el("tut-copy");
    copy.classList.remove("out");
    void copy.offsetWidth;
    copy.style.animation = "none"; void copy.offsetWidth; copy.style.animation = "";
    tBeat = 0; transiting = false;
    setEmphasis(beat.focus, false);
    paintProgress();
  }
  var FADE_MS = 220;
  function go(n) {
    if (transiting) return;
    // The end of the last beat HOLDS rather than closing: the closing card is
    // showing two buttons, and auto-dismissing it would yank them away from
    // someone reaching for one. A real match still closes it instantly.
    if (n >= BEATS.length) { auto = false; paintProgress(); return; }
    var copy = el("tut-copy");
    var first = (i < 0);
    if (!first && copy) copy.classList.add("out");     // fade the old lines away
    transiting = true;
    setTimeout(function () { i = Math.max(0, n); paint(i); }, first ? 0 : FADE_MS);
  }
  function setPaused(p) {
    paused = p;
    var b = el("tut-pause");
    if (b) { b.innerHTML = paused ? "&#9654;" : "&#10073;&#10073;"; }
  }

  function begin() {
    if (mode !== "welcome") return;
    // Transition, not a cut: the copy fades out, and because the camera is
    // already alive on the welcome frame, switching to beat one's frame is an
    // ordinary tween rather than a jump.
    var w = el("tut-welcome");
    // Caption in first, so the free area is final before anything moves; the
    // title then fades over the top of a camera move already under way. It is
    // made transparent BEFORE it is given display - the frame loop keeps it at
    // zero until the settle lands, but the loop runs a frame after this, and
    // that one frame painted the first step's text as a visible flash.
    var rn = el("tut-run"); if (rn) rn.style.opacity = "0";
    tut.classList.add("is-running");
    if (w) {
      w.style.display = "grid"; w.style.opacity = "1";
      w.style.transition = "opacity .4s ease";
      requestAnimationFrame(function () { w.style.opacity = "0"; });
      setTimeout(function () { w.style.display = ""; w.style.opacity = ""; w.style.transition = ""; }, 460);
    }
    mode = "playing";
    settling = true; settleDir = 1;   // cast settles into the working arrangement
    go(0);
  }
  // The handoff flight: each disc of the cast literally travels between its
  // tutorial position and its seat in the corner map, on THIS canvas, and the
  // widget swap happens only once the geometry already matches. There is no
  // stage transform and no second flying element - the discs are the motion.
  var hand = null;   // { t, from:{id:{x,y,r}}, to:{id:{x,y,r}}, dir: 1 close / -1 open }
  var openedFromMap = false;   // suppresses the welcome fade-in on replays
  var HAND_MS = 700;
  function mapSeats(atMs) {
    var cvm = document.getElementById("wmap-cv");
    if (!cvm) return null;
    var rc = cvm.getBoundingClientRect();
    if (!rc.width || !rc.height) return null;
    var w = rc.width, h = rc.height, CHIPH = 4, GAPS = 4;   // mini-map metrics
    var rr = Math.max(10, Math.min(w * .07, h * .14, h * .22 - CHIPH - GAPS));
    // Slot index k drives the map's idle drift, and the drift is a pure
    // function of time - so a flight can PREDICT where a seat will be at
    // touchdown and land on the drifted position, not the resting one.
    // Landing on the resting position was the jitter: the live map picks up
    // a couple of pixels away from where the disc stopped.
    var F = { mod: { x: .5, y: .18, k: -1 }, you: { x: .112, y: .436, k: 0 },
              nova: { x: .312, y: .75, k: 1 }, aria: { x: .688, y: .75, k: 2 },
              dex: { x: .888, y: .436, k: 3 } };
    var ts = (atMs === undefined ? performance.now() : atMs) / 1000;
    var out = { _w: rc.width };
    NODES.forEach(function (n) {
      var f2 = F[n.id];
      var dx = f2.k < 0 ? 0 : Math.sin(ts * .5 + f2.k * 2.1) * 2;
      var dy = f2.k < 0 ? 0 : Math.cos(ts * .43 + f2.k * 1.3) * 1.5;
      out[n.id] = { x: rc.left + w * f2.x + dx,
                    y: rc.top + Math.min(h * f2.y, h - rr - CHIPH - GAPS - 3) + dy,
                    r: rr };
    });
    return out;
  }
  function mapMeLabel(seats) {
    // The exact label the map will draw for you, its truncation rule and all,
    // so the chip that lands is the chip that stays.
    var who = (typeof agent !== "undefined" && agent) ? agent : (window.egAgent || null);
    if (!seats || !who) return null;
    var lbl = String(who);
    ctx.font = "600 10px Inter, system-ui, sans-serif";
    var maxTw = seats._w * .205;
    if (ctx.measureText(lbl).width + 6 > maxTw) {
      while (lbl.length > 2 && ctx.measureText(lbl + "\u2026").width + 6 > maxTw) {
        lbl = lbl.slice(0, -1);
      }
      lbl += "\u2026";
    }
    return lbl;
  }
  function seatToWorld(s2) {
    return { x: view.wx + (s2.x - view.cx) / view.s,
             y: view.wy + (s2.y - view.cy) / view.s,
             r: s2.r / view.s };
  }

  var leaving = false;
  function finish(instant) {
    if (leaving) return;
    leaving = true;
    auto = true; setPaused(false); transiting = false;
    var done = function () {
      if (raf) cancelAnimationFrame(raf);
      raf = null; mode = "idle"; hand = null;
      tut.hidden = true; tut.classList.remove("is-running");
      tut.classList.remove("leave"); tut.classList.remove("gone");
      tut.classList.remove("from-map"); leaving = false;
      window.__tutUserRun = false;   // next run is auto unless replayed again
      // EVERY close path leaves the replay pill reachable - including the
      // instant close when a real match interrupts the intro.
      if (window.tutorialDidClose) try { window.tutorialDidClose(); } catch (e) {}
    };
    // A real match arriving closes it NOW; finishing normally dissolves into
    // the watch page already sitting underneath - and if that page has the
    // corner match map, the cast flies into it.
    if (instant) { done(); return; }
    var seats = mapSeats(performance.now() + HAND_MS);
    if (seats && view.s) {
      // The real thing: every disc flies from where it is on screen right now
      // to its seat in the corner map. The widget underneath is revealed by
      // the final fade only when the discs already sit on its seats.
      var from = {}, to = {};
      NODES.forEach(function (n) {
        var c2 = nodeAt(n, tAbs);
        from[n.id] = { x: c2.x, y: c2.y, r: c2.r };
        to[n.id] = seatToWorld(seats[n.id]);
      });
      hand = { t: 0, from: from, to: to, dir: 1, meLbl: mapMeLabel(seats) };
      mode = "hand";
      tut.classList.add("leave");
      // The widget lights up only as the discs TOUCH DOWN on its seats; any
      // earlier and its own drawing sits in the corner as a duplicate
      // destination while the cast is still flying toward it.
      setTimeout(function () {
        if (window.tutorialWillClose) try { window.tutorialWillClose(); } catch (e2) {}
        tut.classList.add("gone");
      }, HAND_MS - 140);
      setTimeout(done, HAND_MS + 90);
    } else {
      tut.classList.add("leave"); tut.classList.add("gone");
      setTimeout(done, 470);
    }
    document.documentElement.style.overflow = "";
    try { localStorage.setItem(seenKey(), "1"); } catch (e) {}
    // Cross-environment: file it with the server too, so the intro will not
    // replay on the OTHER site (local sandbox vs hosted) either.
    try { if (window.EG_FIRSTRUN) window.EG_FIRSTRUN.mark("tut"); } catch (e) {}
  }

  window.tutorialStop = function () { if (mode !== "idle") finish(true); };
  window.tutorialMaybeStart = function () {
    if (mode !== "idle" || !tut.hidden) return;
    // ?tut=0 suppresses the auto-open (debugging, support, screenshots);
    // the replay pill still appears so the intro stays reachable.
    try {
      if (new URLSearchParams(location.search).get("tut") === "0") {
        return;
      }
    } catch (e) {}
    try {
      if (localStorage.getItem(seenKey())) {
        return;
      }
    } catch (e) {}
    // Already seen on the other environment (shared first-run state).
    try {
      if (window.EG_FIRSTRUN && window.EG_FIRSTRUN.flags["tut"]) {
        return;
      }
    } catch (e) {}
    var seats = mapSeats();   // measured BEFORE the widget hides itself
    if (window.tutorialWillOpen) try { window.tutorialWillOpen(); } catch (e) {}
    tut.hidden = false; tut.classList.remove("is-running");
    if (seats) tut.classList.add("from-map");
    document.documentElement.style.overflow = "hidden";
    if (!resize()) requestAnimationFrame(resize);
    mode = "welcome"; auto = true; setPaused(false); transiting = false; tBeat = 0;
    tAbs = 0;   // replay gets the same entrance: cast fades in after the title
    box = safeBox(); fitBoard(true); setEmphasis(null, true);
    fitLast = null;
    settle = 0; settling = false;
    last = 0;
    hand = null;
    if (seats && view.s) {
      // The discs REVERSE the handoff: they lift out of the map's seats and
      // travel to their welcome positions while the backdrop fades in under
      // them - the widget they left goes dark the same instant.
      var from = {}, to = {};
      NODES.forEach(function (n) {
        var c2 = nodeAt(n, tAbs);
        to[n.id] = { x: c2.x, y: c2.y, r: c2.r };
        from[n.id] = seatToWorld(seats[n.id]);
      });
      hand = { t: 0, from: from, to: to, dir: -1, meLbl: mapMeLabel(seats) };
    }
    openedFromMap = !!(seats && view.s);
    raf = requestAnimationFrame(frame);
  };

  var rt;
  window.addEventListener("resize", function () {
    clearTimeout(rt);
    rt = setTimeout(function () {
      if (!resize()) return;
      box = safeBox(); fitBoard(true);
    }, 150);
  });
  el("tut-go").onclick = begin;
  el("tut-later").onclick = function () { finish(); };
  el("tut-skip").onclick = function () { finish(); };
  var doneBtn = el("tut-done");
  if (doneBtn) doneBtn.onclick = function () { finish(); };
  var againBtn = el("tut-again");
  if (againBtn) againBtn.onclick = function () {
    auto = true; setPaused(false); go(0);
  };
  var restartBtn = el("tut-restart");
  if (restartBtn) restartBtn.onclick = function () {
    if (mode !== "playing") return;
    // Replay THIS beat from its top: reveal and choreography both restart.
    seenBeats[i] = false; shown = -1; tBeat = 0;
    renderSteps(0);
  };
  // A bullet is a bookmark: click one to jump the beat's clock to the moment
  // that line appeared, replaying the motion it narrates.
  el("tut-body").addEventListener("click", function (ev) {
    if (mode !== "playing") return;
    var li = ev.target && ev.target.closest ? ev.target.closest("li") : null;
    if (!li || li.classList.contains("soon")) return;
    var k = Array.prototype.indexOf.call(el("tut-body").children, li);
    var st = beat && beat.steps && beat.steps[k];
    if (!st) return;
    seenBeats[i] = false; shown = -1;
    tBeat = Math.max(0, st.at - .01);
  });
  // Going back means "let me re-read": auto-advance stops so nothing moves on
  // without you. Going forward means "carry on": auto-advance resumes. Pause is
  // independent of both.
  function toWelcome() {
    // Back past step one is the welcome screen, and the cast walks back to
    // its welcome arrangement the same way it left.
    mode = "welcome"; beat = null; i = -1; tBeat = 0; transiting = false;
    auto = false; setPaused(false);
    settling = true; settleDir = -1;
    setEmphasis(null, false);
    var card = document.querySelector(".tut-card");
    if (card) card.classList.remove("dim");
    tut.classList.remove("is-running");
  }
  function back() { auto = false; if (i === 0) { toWelcome(); return; } go(i - 1); }
  function fwd()  { auto = true; setPaused(false); go(i + 1); }
  el("tut-prev").onclick = back;
  el("tut-next").onclick = fwd;
  el("tut-pause").onclick = function () { setPaused(!paused); };
  el("tut-dots").onclick = function (e) {
    var k = e.target && e.target.getAttribute && e.target.getAttribute("data-k");
    if (k === null || k === undefined) return;
    k = parseInt(k, 10);
    if (k < i) auto = false; else { auto = true; setPaused(false); }
    go(k);
  };
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && mode !== "idle") finish();
    if (e.key === "Enter" && mode === "welcome") begin();
    if (mode !== "playing") return;
    if (e.key === "ArrowRight") fwd();
    if (e.key === "ArrowLeft") back();
    if (e.key === " ") { e.preventDefault(); setPaused(!paused); }
  });
  var rep = el("tut-replay");
  if (rep) rep.onclick = function () {
    try { localStorage.removeItem(seenKey()); } catch (e) {}
    // An EXPLICIT replay is the user's choice: the watch page must not cut
    // it short when live match mail arrives (unlike the auto-run intro,
    // which always yields to a real match).
    window.__tutUserRun = true;
    mode = "idle"; tut.hidden = true; window.tutorialMaybeStart();
  };
})();
</script>
""".replace("__BEATS__", str(_BEAT_MS)).replace("__AGENT__", agent_key_expr)
