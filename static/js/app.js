/* Finance Dashboard Pro - App JavaScript */

// --- Theme toggle ---
function toggleTheme() {
  var html = document.documentElement;
  var current = html.getAttribute("data-theme");
  var next = current === "dark" ? "light" : "dark";
  html.setAttribute("data-theme", next);
  try { localStorage.setItem("theme", next); } catch (e) {}
}

(function () {
  try {
    var saved = localStorage.getItem("theme");
    if (saved) document.documentElement.setAttribute("data-theme", saved);
  } catch (e) {}
})();

// --- Sidebar toggle (mobile) ---
function toggleSidebar() {
  var sidebar = document.getElementById("sidebar");
  var overlay = document.getElementById("sidebarOverlay");
  if (sidebar) sidebar.classList.toggle("open");
  if (overlay) overlay.classList.toggle("active");
}

// --- Notifications panel ---
function toggleNotifications() {
  var panel = document.getElementById("notifPanel");
  if (!panel) return;
  panel.classList.toggle("show");
  if (panel.classList.contains("show")) loadNotifications();
}

function loadNotifications() {
  var list = document.getElementById("notifList");
  if (!list) return;
  fetch("/ai/notifications")
    .then(function (r) { return r.json(); })
    .then(function (data) {
      if (!data.notifications || data.notifications.length === 0) {
        list.innerHTML = '<p class="notif-empty">No notifications</p>';
        return;
      }
      list.innerHTML = data.notifications.map(function (n) {
        return '<div class="notif-item ' + (n.is_read ? "" : "unread") + '">' +
          '<div class="notif-title">' + n.title + "</div>" +
          '<div class="notif-msg">' + n.message + "</div>" +
          '<span class="notif-time">' + n.created_at + "</span></div>";
      }).join("");
    })
    .catch(function () {
      list.innerHTML = '<p class="notif-empty">Failed to load</p>';
    });
}

function markAllRead() {
  fetch("/ai/notifications/read-all", { method: "POST" })
    .then(function () {
      var badge = document.querySelector(".notif-badge");
      if (badge) badge.remove();
      loadNotifications();
    });
}

// --- Global search ---
function handleSearch(e) {
  if (e.key === "Enter") {
    var q = e.target.value.trim();
    if (q) window.location.href = "/transactions?q=" + encodeURIComponent(q);
  }
}

// --- Bulk select ---
function toggleAll(checkbox) {
  document.querySelectorAll(".row-checkbox").forEach(function (cb) {
    cb.checked = checkbox.checked;
  });
}

// --- Close notification panel on outside click ---
document.addEventListener("click", function (e) {
  var panel = document.getElementById("notifPanel");
  var wrapper = e.target.closest(".notif-wrapper");
  if (panel && panel.classList.contains("show") && !wrapper) {
    panel.classList.remove("show");
  }
});
