(function () {
  "use strict";

  const dialog = document.querySelector("[data-order-dialog]");
  const title = document.querySelector("[data-dialog-title]");
  const loading = document.querySelector("[data-dialog-loading]");
  const fields = document.querySelector("[data-dialog-fields]");
  const errorBox = document.querySelector("[data-dialog-error]");
  const errorText = document.querySelector("[data-dialog-error-text]");
  const retryButton = document.querySelector("[data-dialog-retry]");
  const actions = document.querySelector("[data-dialog-actions]");
  const toast = document.querySelector("[data-toast]");
  const csrfToken = (document.querySelector('meta[name="csrf-token"]') || {}).content || "";

  let currentOrder = null;
  let lastTrigger = null;
  let toastTimer = null;
  let requestNumber = 0;

  const transitionLabels = {
    scheduled: [["working", "开始作业"], ["blocked", "标记阻断"]],
    working: [["completed", "标记完成"], ["blocked", "标记阻断"]],
    blocked: [["scheduled", "恢复待作业"]],
    completed: [],
  };

  function showToast(message) {
    if (!toast) {
      return;
    }
    toast.textContent = message;
    toast.classList.remove("is-error");
    toast.hidden = false;
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(function () {
      toast.hidden = true;
    }, 4500);
  }

  function hideError() {
    if (errorBox) {
      errorBox.hidden = true;
    }
  }

  function showError(message, canRetry) {
    if (!errorBox) {
      return;
    }
    if (errorText) {
      errorText.textContent = message;
    }
    if (retryButton) {
      retryButton.hidden = !canRetry;
    }
    errorBox.hidden = false;
  }

  function setField(name, value) {
    const node = document.querySelector('[data-field="' + name + '"]');
    if (node) {
      node.textContent = value || "未填写";
    }
  }

  function formatWindow(order) {
    const options = {
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
      timeZone: "Asia/Shanghai",
    };
    const start = new Date(order.window_start).toLocaleTimeString("zh-CN", options);
    const end = new Date(order.window_end).toLocaleTimeString("zh-CN", options);
    return start + "–" + end;
  }

  function renderActions(order) {
    if (!actions) {
      return;
    }
    actions.replaceChildren();
    actions.hidden = false;
    const choices = transitionLabels[order.status] || [];
    if (choices.length === 0) {
      const note = document.createElement("p");
      note.className = "no-actions";
      note.textContent = "已完成，无可用操作";
      actions.appendChild(note);
      return;
    }
    choices.forEach(function (choice, index) {
      const button = document.createElement("button");
      button.type = "button";
      button.className =
        choice[0] === "blocked" || index > 0 ? "button-secondary" : "button-primary";
      button.dataset.transitionTo = choice[0];
      button.textContent = choice[1];
      actions.appendChild(button);
    });
  }

  function populateOrder(order, focusTitle) {
    currentOrder = order;
    if (title) {
      title.textContent = "任务详情 · " + order.reference;
    }
    setField("reference", order.reference);
    setField("vessel_name", order.vessel_name);
    setField("berth", order.berth_code + " · " + order.berth_name);
    setField("window", formatWindow(order));
    setField("status", order.status_label);
    setField("priority", order.priority_label);
    setField("operator", order.operator_name || "未分配");
    setField(
      "cargo",
      order.cargo_kind_label + " · " + order.tonnes + " 吨 · " + order.cargo_description
    );
    setField("notes", order.notes);
    setField("version", String(order.version));
    if (loading) {
      loading.hidden = true;
    }
    hideError();
    if (fields) {
      fields.hidden = false;
    }
    renderActions(order);
    if (focusTitle && title) {
      title.focus();
    }
  }

  function syncOrderNodes(order) {
    document
      .querySelectorAll('[data-order-id="' + order.id + '"]')
      .forEach(function (node) {
        node.dataset.version = String(order.version);
        const label = node.querySelector("[data-status-label]");
        if (label) {
          label.textContent = order.status_label;
          label.className = "badge status-" + order.status;
        }
      });
  }

  async function loadOrder(orderId, options) {
    const focusTitle = !options || options.focusTitle !== false;
    const requestId = ++requestNumber;
    hideError();
    if (loading) {
      loading.hidden = false;
    }
    if (fields) {
      fields.hidden = true;
    }
    if (actions) {
      actions.hidden = true;
    }
    try {
      const response = await fetch("/api/orders/" + orderId + "/", {
        headers: { Accept: "application/json" },
      });
      if (!response.ok) {
        throw new Error("load_failed");
      }
      const order = await response.json();
      if (requestId !== requestNumber || !dialog || !dialog.open) {
        return;
      }
      populateOrder(order, focusTitle);
    } catch (error) {
      if (requestId !== requestNumber) {
        return;
      }
      if (loading) {
        loading.hidden = true;
      }
      showError("读取任务失败，请稍后重试。", true);
    }
  }

  function openOrder(trigger) {
    if (!dialog || typeof dialog.showModal !== "function") {
      return;
    }
    lastTrigger = trigger;
    requestNumber += 1;
    if (title) {
      title.textContent = "任务详情";
    }
    hideError();
    if (loading) {
      loading.hidden = false;
    }
    if (fields) {
      fields.hidden = true;
    }
    if (actions) {
      actions.hidden = true;
    }
    if (!dialog.open) {
      dialog.showModal();
    }
    loadOrder(trigger.getAttribute("data-open-order"), { focusTitle: true });
  }

  function setActionsDisabled(disabled) {
    if (!actions) {
      return;
    }
    actions.querySelectorAll("button").forEach(function (button) {
      button.disabled = disabled;
    });
  }

  async function transitionOrder(target) {
    if (!currentOrder) {
      return;
    }
    const order = currentOrder;
    setActionsDisabled(true);
    hideError();
    try {
      const response = await fetch(order.transition_url, {
        method: "POST",
        headers: {
          Accept: "application/json",
          "Content-Type": "application/json",
          "X-CSRFToken": csrfToken,
        },
        body: JSON.stringify({ to: target, version: order.version }),
      });
      const data = await response.json().catch(function () {
        return {};
      });
      if (response.ok && data.order) {
        populateOrder(data.order, true);
        syncOrderNodes(data.order);
        showToast(data.message || "状态已更新为「" + data.order.status_label + "」");
        return;
      }
      if (response.status === 409) {
        const latestResponse = await fetch("/api/orders/" + order.id + "/", {
          headers: { Accept: "application/json" },
        });
        const latest = await latestResponse.json();
        const retried = await fetch(order.transition_url, {
          method: "POST",
          headers: {
            Accept: "application/json",
            "Content-Type": "application/json",
            "X-CSRFToken": csrfToken,
          },
          body: JSON.stringify({ to: target, version: latest.version }),
        });
        const retriedData = await retried.json().catch(function () {
          return {};
        });
        if (retried.ok && retriedData.order) {
          populateOrder(retriedData.order, true);
          syncOrderNodes(retriedData.order);
          showToast(
            retriedData.message || "状态已更新为「" + retriedData.order.status_label + "」"
          );
          return;
        }
        showError(retriedData.message || "状态更新失败，请稍后重试。", false);
        return;
      }
      showError(data.message || "状态更新失败，请稍后重试。", false);
    } catch (error) {
      showError("状态更新失败，请稍后重试。", false);
    } finally {
      setActionsDisabled(false);
    }
  }

  document.addEventListener("click", function (event) {
    const trigger = event.target.closest("[data-open-order]");
    if (trigger) {
      openOrder(trigger);
      return;
    }
    const closeButton = event.target.closest("[data-dialog-close]");
    if (closeButton && dialog) {
      dialog.close();
      return;
    }
    const transition = event.target.closest("[data-transition-to]");
    if (transition) {
      transitionOrder(transition.dataset.transitionTo);
    }
  });

  if (retryButton) {
    retryButton.addEventListener("click", function () {
      const orderId = currentOrder
        ? currentOrder.id
        : lastTrigger && lastTrigger.getAttribute("data-open-order");
      if (orderId) {
        loadOrder(orderId, { focusTitle: true });
      }
    });
  }

  if (dialog) {
    dialog.addEventListener("keydown", function (event) {
      if (event.key !== "Tab") {
        return;
      }
      const focusable = Array.from(
        dialog.querySelectorAll(
          'button:not([disabled]), a[href], input:not([disabled]), ' +
            'select:not([disabled]), textarea:not([disabled]), ' +
            '[tabindex]:not([tabindex="-1"])'
        )
      ).filter(function (element) {
        return element.getClientRects().length > 0;
      });
      if (focusable.length === 0) {
        event.preventDefault();
        return;
      }
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      const active = document.activeElement;
      if (event.shiftKey) {
        if (
          active === first ||
          active === dialog ||
          !dialog.contains(active) ||
          !focusable.includes(active)
        ) {
          event.preventDefault();
          last.focus();
        }
      } else if (active === last || !dialog.contains(active)) {
        event.preventDefault();
        first.focus();
      }
    });
    dialog.addEventListener("close", function () {
      if (lastTrigger && document.contains(lastTrigger)) {
        lastTrigger.focus();
      }
    });
  }

  const refreshButton = document.querySelector("[data-refresh]");
  if (refreshButton) {
    refreshButton.addEventListener("click", function () {
      window.location.reload();
    });
  }

  const disclosure = document.querySelector("[data-filter-disclosure]");
  if (disclosure) {
    const desktop = window.matchMedia("(min-width: 1200px)");
    const params = new URLSearchParams(window.location.search);
    const hasActiveFilter = ["q", "status", "priority"].some(function (key) {
      return Boolean((params.get(key) || "").trim());
    });
    let touched = false;
    const summary = disclosure.querySelector("summary");
    if (summary) {
      summary.addEventListener("click", function () {
        touched = true;
      });
    }
    function syncDisclosure() {
      if (desktop.matches) {
        disclosure.open = true;
      } else if (!touched) {
        disclosure.open = hasActiveFilter;
      }
    }
    syncDisclosure();
    if (typeof desktop.addEventListener === "function") {
      desktop.addEventListener("change", syncDisclosure);
    } else if (typeof desktop.addListener === "function") {
      desktop.addListener(syncDisclosure);
    }
  }
})();
