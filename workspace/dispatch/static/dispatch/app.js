(function () {
  "use strict";

  var dialog = document.querySelector("[data-order-dialog]");
  var title = document.querySelector("[data-dialog-title]");
  var loading = document.querySelector("[data-dialog-loading]");
  var fields = document.querySelector("[data-dialog-fields]");
  var errorBox = document.querySelector("[data-dialog-error]");
  var refreshButton = document.querySelector("[data-refresh]");

  function readText(root, selector) {
    var node = root.querySelector(selector);
    return node ? node.textContent.trim() : "";
  }

  function formatWindow(order) {
    var start = new Date(order.window_start);
    var end = new Date(order.window_end);
    var options = { hour: "2-digit", minute: "2-digit", hour12: false };
    return start.toLocaleTimeString("zh-CN", options) + "–" + end.toLocaleTimeString("zh-CN", options);
  }

  function setField(name, value) {
    var node = document.querySelector('[data-field="' + name + '"]');
    if (node) {
      node.textContent = value || "未填写";
    }
  }

  function populate(order) {
    title.textContent = "任务详情";
    setField("reference", order.reference);
    setField("vessel_name", order.vessel_name);
    setField("berth", order.berth_code + " · " + order.berth_name);
    setField("window", formatWindow(order));
    setField("status", order.status_label);
    setField("priority", order.priority_label);
    setField("operator", order.operator_name || "未分配");
    setField("cargo", order.cargo_kind_label + " · " + order.tonnes + " 吨 · " + order.cargo_description);
    setField("notes", order.notes);
    setField("version", String(order.version));
    loading.hidden = true;
    errorBox.hidden = true;
    fields.hidden = false;
  }

  function openOrder(orderId) {
    if (!dialog || typeof dialog.showModal !== "function") {
      return;
    }
    loading.hidden = false;
    fields.hidden = true;
    errorBox.hidden = true;
    title.textContent = "任务详情";
    if (!dialog.open) {
      dialog.showModal();
    }
    fetch("/api/orders/" + orderId + "/", { headers: { Accept: "application/json" } })
      .then(function (response) {
        if (!response.ok) {
          throw new Error("load_failed");
        }
        return response.json();
      })
      .then(populate)
      .catch(function () {
        loading.hidden = true;
        errorBox.textContent = "读取任务失败，请稍后重试。";
        errorBox.hidden = false;
      });
  }

  document.addEventListener("click", function (event) {
    var trigger = event.target.closest("[data-open-order]");
    if (trigger) {
      openOrder(trigger.getAttribute("data-open-order"));
      return;
    }
    var closeButton = event.target.closest("[data-dialog-close]");
    if (closeButton && dialog) {
      dialog.close();
    }
  });

  if (refreshButton) {
    refreshButton.addEventListener("click", function () {
      window.location.reload();
    });
  }
})();
