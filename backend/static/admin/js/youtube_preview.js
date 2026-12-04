(function () {
  "use strict";

  function parseYoutubeId(raw) {
    if (!raw) return null;
    var val = raw.trim();
    if (!val) return null;
    try {
      var u = new URL(val);
      var host = u.hostname.replace(/^www\./, "").toLowerCase();
      var id = "";
      if (host === "youtu.be") {
        id = u.pathname.split("/").filter(Boolean)[0] || "";
      } else if (
        host === "youtube.com" ||
        host === "m.youtube.com" ||
        host === "music.youtube.com" ||
        host === "youtube-nocookie.com"
      ) {
        if (u.pathname === "/watch") {
          id = u.searchParams.get("v") || "";
        } else {
          var parts = u.pathname.split("/").filter(Boolean);
          if (parts.length >= 2 && ["shorts", "embed", "live", "v"].indexOf(parts[0]) !== -1) {
            id = parts[1];
          }
        }
      } else {
        return { valid: false, message: "Use a youtube.com/watch, youtu.be, or youtube.com/shorts link." };
      }
      if (/^[A-Za-z0-9_-]{11}$/.test(id)) {
        return { valid: true, id: id };
      }
      return { valid: false, message: "Could not find an 11-character YouTube video ID." };
    } catch (err) {
      return { valid: false, message: "Enter a full URL starting with https://..." };
    }
  }

  function attachHint(input) {
    if (input.dataset.ytBound === "1") return;
    input.dataset.ytBound = "1";

    var hint = document.createElement("div");
    hint.className = "youtube-live-hint";
    input.parentNode.appendChild(hint);

    function update() {
      var val = input.value.trim();
      if (!val) {
        hint.textContent = "";
        hint.className = "youtube-live-hint";
        return;
      }
      var res = parseYoutubeId(val);
      if (res && res.valid) {
        hint.textContent = "✓ Valid YouTube video ID: " + res.id;
        hint.className = "youtube-live-hint is-valid";
      } else {
        hint.textContent = "✕ " + (res ? res.message : "Invalid YouTube link.");
        hint.className = "youtube-live-hint is-invalid";
      }
    }

    input.addEventListener("input", update);
    input.addEventListener("blur", update);
    update();
  }

  function initAll(root) {
    var inputs = (root || document).querySelectorAll(".youtube-url-input");
    inputs.forEach(attachHint);
  }

  document.addEventListener("DOMContentLoaded", function () {
    initAll(document);
    if (window.django && window.django.jQuery) {
      window.django.jQuery(document).on("formset:added", function (event, $row) {
        initAll($row && $row[0] ? $row[0] : document);
      });
    }
  });
})();
