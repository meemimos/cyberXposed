/* Installable app: registers the service worker (sw.js), offers "Install app" only when the browser allows it,
   shows Safari users how to add to Home Screen, and shows one grey line with the data date while offline.
   Nothing here pops up unasked. No push notifications. */
(function () {
  var me = document.currentScript, root = new URL("../", me ? me.src : location.href).href;
  var KEY = "cx-synced", standalone = matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
  if ("serviceWorker" in navigator) addEventListener("load", function () { navigator.serviceWorker.register(root + "sw.js", { scope: root }).catch(function () {}); });

  function fmt(t) {
    try { return new Intl.DateTimeFormat("en-AU", { timeZone: "Australia/Sydney", day: "numeric", month: "short", hour: "numeric", minute: "2-digit", timeZoneName: "short" }).format(new Date(+t)).replace(/ ([ap]m)/, function (m, x) { return " " + x.toUpperCase(); }); }
    catch (e) { return new Date(+t).toLocaleString(); }
  }
  function stamp() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  window.cxDataAsOf = function () { var t = stamp(); return t ? "Data as of " + fmt(t) : "Showing the last saved copy"; };

  /* Offline line: one grey row under the nav, gone when back online */
  var bar;
  function offline() {
    if (navigator.onLine) { if (bar) bar.hidden = true; return; }
    if (!bar) {
      bar = document.createElement("div"); bar.className = "pwa-off"; bar.setAttribute("role", "status");
      var nav = document.querySelector("nav.nav"); (nav && nav.parentNode ? nav.parentNode.insertBefore(bar, nav.nextSibling) : document.body.prepend(bar));
    }
    bar.innerHTML = '<span class="pwa-dot" aria-hidden="true"></span><span><b>Offline.</b> ' + window.cxDataAsOf() + "</span>";
    bar.hidden = false;
  }
  addEventListener("online", function () { offline(); try { localStorage.setItem(KEY, Date.now()); } catch (e) {} });
  addEventListener("offline", offline);
  document.addEventListener("DOMContentLoaded", function () {
    if (navigator.onLine) { try { localStorage.setItem(KEY, Date.now()); } catch (e) {} }
    offline();
    var btns = [].slice.call(document.querySelectorAll(".pwa-inst"));
    var ios = /iphone|ipad|ipod/i.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
    var safari = ios && !/crios|fxios|edgios/i.test(navigator.userAgent), deferred = null;
    function show(on) { btns.forEach(function (b) { b.hidden = !on; }); }
    if (standalone) return show(false);
    if (safari) show(true);
    addEventListener("beforeinstallprompt", function (e) { e.preventDefault(); deferred = e; show(true); });
    addEventListener("appinstalled", function () { deferred = null; show(false); if (window.cxTrack) window.cxTrack("Install"); });
    btns.forEach(function (b) {
      b.addEventListener("click", function () {
        if (deferred) { deferred.prompt(); deferred.userChoice.then(function (c) { if (c.outcome === "accepted") show(false); deferred = null; }); }
        else if (safari) sheet(b);
      });
    });
  });

  /* Safari has no install prompt: a small sheet with the three steps, opened only from the button */
  function sheet(from) {
    var d = document.getElementById("pwaSheet");
    if (!d) {
      d = document.createElement("dialog"); d.id = "pwaSheet"; d.className = "pwa-sheet"; d.setAttribute("aria-labelledby", "pwaT");
      d.innerHTML = '<div class="pwa-hd"><img src="' + root + 'assets/icon-192.png" alt="" width="52" height="52"><div><h2 id="pwaT">Add to Home Screen</h2><p>Opens full screen and works offline</p></div>'
        + '<button type="button" class="pwa-x" aria-label="Close"><svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path d="M7 7l10 10M17 7L7 17" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg></button></div>'
        + '<ol class="pwa-steps"><li><span class="pwa-n">1</span><span>Tap <span class="pwa-share" aria-label="Share"><svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path d="M12 15V4M8 8l4-4 4 4M6 11v9h12v-9" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></span> Share in Safari\'s toolbar</span></li>'
        + '<li><span class="pwa-n">2</span><span>Choose <b>Add to Home Screen</b></span></li><li><span class="pwa-n">3</span><span>Tap <b>Add</b></span></li></ol>';
      document.body.appendChild(d);
      d.querySelector(".pwa-x").addEventListener("click", function () { d.close(); });
      d.addEventListener("click", function (e) { if (e.target === d) d.close(); });
      d.addEventListener("close", function () { if (d._from) d._from.focus(); });
    }
    d._from = from; d.showModal();
  }
})();
