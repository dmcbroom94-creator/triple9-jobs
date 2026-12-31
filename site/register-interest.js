/* ============================================================================
   REGISTER INTEREST — compact signup wired to the existing job alerts Worker
   (same endpoint, same fields, same consent rules as /job-alerts/).
   Blocks carry data-t9-ri plus data-cat / data-keyword / data-ranks so a
   closed vacancy or a zero-vacancy page pre-fills the alert picks.
   Added 31 Dec 2026 (Tier 2, M1). No new data handling: submissions go to
   the same /subscribe endpoint as every other Triple 9 job alert.
   ========================================================================== */
(function () {
  var ENDPOINT = "https://triple9-job-alerts.zolosmedia.workers.dev/subscribe";

  function wire(block) {
    var form = block.querySelector(".t9-ri-form");
    if (!form) return;
    var emailInput = form.querySelector('input[type="email"]');
    var consent = form.querySelector(".t9-ri-consent");
    var btn = form.querySelector('button[type="submit"]');
    var msg = form.querySelector(".t9-ri-msg");
    var org = block.getAttribute("data-org") || "this employer";

    function show(text, ok) {
      msg.textContent = text;
      msg.style.display = "block";
      msg.style.color = ok ? "#0B6E2F" : "#B00020";
    }

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var email = (emailInput.value || "").trim();
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) {
        show("Please enter a valid email address — for example name@example.co.uk.", false);
        emailInput.focus();
        return;
      }
      if (consent && !consent.checked) {
        show("Please tick the consent box so we are allowed to email you.", false);
        return;
      }
      var payload = {
        email: email,
        categories: [block.getAttribute("data-cat") || "police"],
        ranks: (block.getAttribute("data-ranks") || "").split(",").filter(Boolean),
        routes: (block.getAttribute("data-routes") || "").split(",").filter(Boolean),
        regions: [],
        keyword: block.getAttribute("data-keyword") || "",
        consent: true,
        source: "register-interest"
      };
      btn.disabled = true;
      btn.textContent = "Registering…";
      fetch(ENDPOINT, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      })
        .then(function (res) {
          return res.json().catch(function () { return {}; }).then(function (body) {
            return { status: res.status, body: body };
          });
        })
        .then(function (result) {
          if (result.status >= 200 && result.status < 300) {
            form.style.display = "none";
            show("You're registered — check your inbox and click the confirmation link to switch your alert on. We'll email you when " + org + " advertises a matching role.", true);
            return;
          }
          btn.disabled = false;
          btn.textContent = "Register my interest";
          if (result.status === 409) {
            show("That email is already signed up for job alerts, so you're covered — new matching roles will come to you. You can change your picks from any alert email.", false);
            return;
          }
          show((result.body && (result.body.error || result.body.message)) || "That did not work. Please check your email address and try again.", false);
        })
        .catch(function () {
          btn.disabled = false;
          btn.textContent = "Register my interest";
          show("That did not work — please check your connection and try again, or use the full job alerts page.", false);
        });
    });
  }

  function init() {
    var blocks = document.querySelectorAll("[data-t9-ri]");
    for (var i = 0; i < blocks.length; i++) wire(blocks[i]);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
