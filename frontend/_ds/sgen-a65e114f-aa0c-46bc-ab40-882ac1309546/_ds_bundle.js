/* @ds-bundle: {"format":3,"namespace":"SGen_a65e11","components":[{"name":"Button","sourcePath":"components/buttons/Button.jsx"},{"name":"IconButton","sourcePath":"components/buttons/IconButton.jsx"},{"name":"Accordion","sourcePath":"components/data-display/Accordion.jsx"},{"name":"Avatar","sourcePath":"components/data-display/Avatar.jsx"},{"name":"AvatarGroup","sourcePath":"components/data-display/Avatar.jsx"},{"name":"Badge","sourcePath":"components/data-display/Badge.jsx"},{"name":"Card","sourcePath":"components/data-display/Card.jsx"},{"name":"EmptyState","sourcePath":"components/data-display/EmptyState.jsx"},{"name":"Stat","sourcePath":"components/data-display/Stat.jsx"},{"name":"Table","sourcePath":"components/data-display/Table.jsx"},{"name":"Tag","sourcePath":"components/data-display/Tag.jsx"},{"name":"Tooltip","sourcePath":"components/data-display/Tooltip.jsx"},{"name":"Alert","sourcePath":"components/feedback/Alert.jsx"},{"name":"Dialog","sourcePath":"components/feedback/Dialog.jsx"},{"name":"ProgressBar","sourcePath":"components/feedback/ProgressBar.jsx"},{"name":"Skeleton","sourcePath":"components/feedback/Skeleton.jsx"},{"name":"Spinner","sourcePath":"components/feedback/Spinner.jsx"},{"name":"Toast","sourcePath":"components/feedback/Toast.jsx"},{"name":"Toaster","sourcePath":"components/feedback/Toast.jsx"},{"name":"Checkbox","sourcePath":"components/forms/Checkbox.jsx"},{"name":"Input","sourcePath":"components/forms/Input.jsx"},{"name":"Radio","sourcePath":"components/forms/Radio.jsx"},{"name":"RadioGroup","sourcePath":"components/forms/Radio.jsx"},{"name":"Select","sourcePath":"components/forms/Select.jsx"},{"name":"Slider","sourcePath":"components/forms/Slider.jsx"},{"name":"Switch","sourcePath":"components/forms/Switch.jsx"},{"name":"Textarea","sourcePath":"components/forms/Textarea.jsx"},{"name":"Breadcrumbs","sourcePath":"components/navigation/Breadcrumbs.jsx"},{"name":"Navbar","sourcePath":"components/navigation/Navbar.jsx"},{"name":"Sidebar","sourcePath":"components/navigation/Sidebar.jsx"},{"name":"Tabs","sourcePath":"components/navigation/Tabs.jsx"},{"name":"AssertionCard","sourcePath":"components/protocol/AssertionCard.jsx"},{"name":"BondStatus","sourcePath":"components/protocol/BondStatus.jsx"},{"name":"ChallengeWindow","sourcePath":"components/protocol/ChallengeWindow.jsx"},{"name":"ConsensusTimeline","sourcePath":"components/protocol/ConsensusTimeline.jsx"},{"name":"EconomicSettlement","sourcePath":"components/protocol/EconomicSettlement.jsx"},{"name":"EvidenceViewer","sourcePath":"components/protocol/EvidenceViewer.jsx"},{"name":"ReadTruthBlock","sourcePath":"components/protocol/ReadTruthBlock.jsx"},{"name":"ResolutionBadge","sourcePath":"components/protocol/ResolutionBadge.jsx"},{"name":"TruthStatus","sourcePath":"components/protocol/TruthStatus.jsx"},{"name":"ValidatorActivity","sourcePath":"components/protocol/ValidatorActivity.jsx"}],"sourceHashes":{"components/buttons/Button.jsx":"b3f1d5144c94","components/buttons/IconButton.jsx":"8539732bab0f","components/data-display/Accordion.jsx":"af53d5bd1e91","components/data-display/Avatar.jsx":"1dc916317ba7","components/data-display/Badge.jsx":"898056319497","components/data-display/Card.jsx":"dc0193725b8a","components/data-display/EmptyState.jsx":"6a7efc445c79","components/data-display/Stat.jsx":"665309d73286","components/data-display/Table.jsx":"52410bd8c1b5","components/data-display/Tag.jsx":"0de0ba934794","components/data-display/Tooltip.jsx":"c8f1bb810d71","components/feedback/Alert.jsx":"568b9ffe8383","components/feedback/Dialog.jsx":"e8242270fda9","components/feedback/ProgressBar.jsx":"2d9060b153ee","components/feedback/Skeleton.jsx":"79175b9ad5a6","components/feedback/Spinner.jsx":"3945d9ff86e1","components/feedback/Toast.jsx":"4e9f9ac451ba","components/forms/Checkbox.jsx":"d2117b7fdddd","components/forms/Input.jsx":"7c2a5e6dd104","components/forms/Radio.jsx":"81c7bb2c7573","components/forms/Select.jsx":"76f123757135","components/forms/Slider.jsx":"ce2c05f62e8e","components/forms/Switch.jsx":"7103653c6624","components/forms/Textarea.jsx":"dfc47570e8ba","components/navigation/Breadcrumbs.jsx":"16c5499aa830","components/navigation/Navbar.jsx":"414dcba6cb15","components/navigation/Sidebar.jsx":"b27c485c5fac","components/navigation/Tabs.jsx":"13892c1c544f","components/protocol/AssertionCard.jsx":"ec6ba34975e5","components/protocol/BondStatus.jsx":"b8135d9ec6e5","components/protocol/ChallengeWindow.jsx":"859f344b8c7b","components/protocol/ConsensusTimeline.jsx":"df6009cac24b","components/protocol/EconomicSettlement.jsx":"6e48c20ecf79","components/protocol/EvidenceViewer.jsx":"e479ff9bcec4","components/protocol/ReadTruthBlock.jsx":"bccba98cea65","components/protocol/ResolutionBadge.jsx":"04152a76b691","components/protocol/TruthStatus.jsx":"f0ef64b8b082","components/protocol/ValidatorActivity.jsx":"b93202d1b77f","ui_kits/console/Shell.jsx":"2d0d80fa2cfb","ui_kits/console/data.js":"61b45aa1b244","ui_kits/console/screens.jsx":"449f1be4b51e"},"inlinedExternals":[],"unexposedExports":[]} */

(() => {

const __ds_ns = (window.SGen_a65e11 = window.SGen_a65e11 || {});

const __ds_scope = {};

(__ds_ns.__errors = __ds_ns.__errors || []);

// components/buttons/Button.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
/* Inject component CSS once — token-driven, supports interaction states
   that inline styles can't express (:hover/:active/:focus/:disabled). */
const CSS = `
.sw-btn{--_bg:var(--action-primary);--_fg:var(--action-primary-text);--_bd:transparent;
  display:inline-flex;align-items:center;justify-content:center;gap:var(--space-2);
  font-family:var(--font-sans);font-weight:var(--weight-medium);letter-spacing:0;
  border:var(--border-thin) solid var(--_bd);border-radius:var(--radius-md);
  background:var(--_bg);color:var(--_fg);cursor:pointer;white-space:nowrap;
  text-decoration:none;user-select:none;transition:background var(--duration-fast) var(--ease-standard),
  border-color var(--duration-fast) var(--ease-standard),transform var(--duration-instant) var(--ease-standard);}
.sw-btn:active{transform:translateY(0.5px);}
.sw-btn:focus-visible{outline:none;box-shadow:0 0 0 2px var(--focus-ring-offset),0 0 0 4px var(--focus-ring);}
.sw-btn[disabled]{cursor:not-allowed;background:var(--disabled-bg);color:var(--disabled-text);
  border-color:var(--disabled-border);transform:none;}
/* sizes */
.sw-btn--sm{font-size:var(--text-sm);padding:6px 12px;min-height:32px;}
.sw-btn--md{font-size:var(--text-sm);padding:9px 16px;min-height:40px;}
.sw-btn--lg{font-size:var(--text-body);padding:12px 22px;min-height:48px;}
/* variants */
.sw-btn--primary{--_bg:var(--action-primary);--_fg:var(--action-primary-text);}
.sw-btn--primary:hover:not([disabled]){--_bg:var(--action-primary-hover);}
.sw-btn--primary:active:not([disabled]){--_bg:var(--action-primary-active);}
.sw-btn--accent{--_bg:var(--action-accent);--_fg:var(--action-accent-text);}
.sw-btn--accent:hover:not([disabled]){--_bg:var(--action-accent-hover);}
.sw-btn--accent:active:not([disabled]){--_bg:var(--action-accent-active);}
.sw-btn--secondary{--_bg:var(--surface-card);--_fg:var(--text-primary);--_bd:var(--border-strong);}
.sw-btn--secondary:hover:not([disabled]){--_bg:var(--surface-hover);}
.sw-btn--secondary:active:not([disabled]){--_bg:var(--surface-active);}
.sw-btn--outline{--_bg:transparent;--_fg:var(--text-primary);--_bd:var(--border-strong);}
.sw-btn--outline:hover:not([disabled]){--_bg:var(--surface-hover);}
.sw-btn--ghost{--_bg:transparent;--_fg:var(--text-primary);}
.sw-btn--ghost:hover:not([disabled]){--_bg:var(--surface-hover);}
.sw-btn--ghost:active:not([disabled]){--_bg:var(--surface-active);}
.sw-btn--text{--_bg:transparent;--_fg:var(--text-link);padding-left:6px;padding-right:6px;min-height:auto;}
.sw-btn--text:hover:not([disabled]){--_fg:var(--text-link-hover);text-decoration:underline;text-underline-offset:3px;}
.sw-btn--danger{--_bg:var(--status-error);--_fg:var(--paper);}
.sw-btn--danger:hover:not([disabled]){--_bg:var(--brick-600);}
.sw-btn--block{display:flex;width:100%;}
.sw-btn__spin{width:1em;height:1em;border:2px solid currentColor;border-right-color:transparent;
  border-radius:50%;animation:sw-btn-spin 0.6s linear infinite;}
@keyframes sw-btn-spin{to{transform:rotate(360deg);}}
@media (prefers-reduced-motion:reduce){.sw-btn__spin{animation-duration:1.2s;}}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-button-css")) {
  const s = document.createElement("style");
  s.id = "sworn-button-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN Button — the primary interactive control.
 * Dark-ink primary by default; clay accent, quiet secondary/ghost/outline,
 * text and danger variants. Renders an <a> when `href` is supplied.
 */
function Button({
  children,
  variant = "primary",
  size = "md",
  block = false,
  loading = false,
  disabled = false,
  leadingIcon = null,
  trailingIcon = null,
  href,
  type = "button",
  className = "",
  ...rest
}) {
  const cls = ["sw-btn", `sw-btn--${variant}`, `sw-btn--${size}`, block ? "sw-btn--block" : "", className].filter(Boolean).join(" ");
  const content = /*#__PURE__*/React.createElement(React.Fragment, null, loading && /*#__PURE__*/React.createElement("span", {
    className: "sw-btn__spin",
    "aria-hidden": "true"
  }), !loading && leadingIcon, children && /*#__PURE__*/React.createElement("span", null, children), !loading && trailingIcon);
  if (href && !disabled) {
    return /*#__PURE__*/React.createElement("a", _extends({
      className: cls,
      href: href
    }, rest), content);
  }
  return /*#__PURE__*/React.createElement("button", _extends({
    className: cls,
    type: type,
    disabled: disabled || loading,
    "aria-busy": loading || undefined
  }, rest), content);
}
Object.assign(__ds_scope, { Button });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/buttons/Button.jsx", error: String((e && e.message) || e) }); }

// components/buttons/IconButton.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-iconbtn{display:inline-flex;align-items:center;justify-content:center;
  border:var(--border-thin) solid transparent;border-radius:var(--radius-md);
  background:transparent;color:var(--text-secondary);cursor:pointer;
  transition:background var(--duration-fast) var(--ease-standard),color var(--duration-fast) var(--ease-standard),border-color var(--duration-fast) var(--ease-standard);}
.sw-iconbtn:hover:not([disabled]){background:var(--surface-hover);color:var(--text-primary);}
.sw-iconbtn:active:not([disabled]){background:var(--surface-active);}
.sw-iconbtn:focus-visible{outline:none;box-shadow:0 0 0 2px var(--focus-ring-offset),0 0 0 4px var(--focus-ring);}
.sw-iconbtn[disabled]{cursor:not-allowed;color:var(--disabled-text);}
.sw-iconbtn--sm{width:32px;height:32px;}
.sw-iconbtn--md{width:40px;height:40px;}
.sw-iconbtn--lg{width:48px;height:48px;}
.sw-iconbtn--solid{background:var(--action-primary);color:var(--action-primary-text);}
.sw-iconbtn--solid:hover:not([disabled]){background:var(--action-primary-hover);color:var(--action-primary-text);}
.sw-iconbtn--outline{border-color:var(--border-strong);color:var(--text-primary);}
.sw-iconbtn--outline:hover:not([disabled]){background:var(--surface-hover);}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-iconbtn-css")) {
  const s = document.createElement("style");
  s.id = "sworn-iconbtn-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN IconButton — a square, icon-only control for toolbars and dense UI.
 * Always pass `label` for screen readers. Variants: ghost (default), solid, outline.
 */
function IconButton({
  icon,
  label,
  variant = "ghost",
  size = "md",
  disabled = false,
  className = "",
  ...rest
}) {
  const cls = ["sw-iconbtn", `sw-iconbtn--${size}`, variant !== "ghost" ? `sw-iconbtn--${variant}` : "", className].filter(Boolean).join(" ");
  return /*#__PURE__*/React.createElement("button", _extends({
    className: cls,
    type: "button",
    "aria-label": label,
    title: label,
    disabled: disabled
  }, rest), icon);
}
Object.assign(__ds_scope, { IconButton });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/buttons/IconButton.jsx", error: String((e && e.message) || e) }); }

// components/data-display/Accordion.jsx
try { (() => {
const CSS = `
.sw-accordion{border:var(--border-thin) solid var(--border-default);border-radius:var(--radius-lg);
  overflow:hidden;font-family:var(--font-sans);background:var(--surface-card);}
.sw-acc-item + .sw-acc-item{border-top:var(--border-thin) solid var(--divider);}
.sw-acc-trigger{display:flex;align-items:center;justify-content:space-between;gap:var(--space-4);
  width:100%;text-align:left;padding:16px 18px;background:transparent;border:none;cursor:pointer;
  font-family:inherit;font-size:var(--text-sm);font-weight:var(--weight-medium);color:var(--text-primary);
  transition:background var(--duration-fast) var(--ease-standard);}
.sw-acc-trigger:hover{background:var(--surface-hover);}
.sw-acc-trigger:focus-visible{outline:none;box-shadow:inset 0 0 0 2px var(--focus-ring);}
.sw-acc-chev{flex-shrink:0;color:var(--text-muted);transition:transform var(--duration-base) var(--ease-standard);}
.sw-acc-chev svg{width:16px;height:16px;stroke:currentColor;stroke-width:2;fill:none;stroke-linecap:round;stroke-linejoin:round;}
.sw-acc-item[data-open="true"] .sw-acc-chev{transform:rotate(180deg);}
.sw-acc-panel{overflow:hidden;display:grid;grid-template-rows:0fr;transition:grid-template-rows var(--duration-base) var(--ease-standard);}
.sw-acc-item[data-open="true"] .sw-acc-panel{grid-template-rows:1fr;}
.sw-acc-panel__inner{min-height:0;}
.sw-acc-body{padding:0 18px 18px;font-size:var(--text-sm);color:var(--text-secondary);line-height:1.6;}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-accordion-css")) {
  const s = document.createElement("style");
  s.id = "sworn-accordion-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN Accordion — progressively-revealed sections (FAQ, spec details,
 * dispute lifecycle steps). Pass `items` ({id,title,content}); `multiple`
 * allows several open at once.
 */
function Accordion({
  items = [],
  defaultOpen = [],
  multiple = false,
  className = ""
}) {
  const [open, setOpen] = React.useState(() => new Set(defaultOpen));
  const toggle = id => {
    setOpen(prev => {
      const next = new Set(multiple ? prev : []);
      if (prev.has(id)) next.delete(id);else next.add(id);
      return next;
    });
  };
  return /*#__PURE__*/React.createElement("div", {
    className: ["sw-accordion", className].filter(Boolean).join(" ")
  }, items.map(it => {
    const isOpen = open.has(it.id);
    return /*#__PURE__*/React.createElement("div", {
      className: "sw-acc-item",
      "data-open": isOpen,
      key: it.id
    }, /*#__PURE__*/React.createElement("button", {
      type: "button",
      className: "sw-acc-trigger",
      "aria-expanded": isOpen,
      onClick: () => toggle(it.id)
    }, /*#__PURE__*/React.createElement("span", null, it.title), /*#__PURE__*/React.createElement("span", {
      className: "sw-acc-chev",
      "aria-hidden": "true"
    }, /*#__PURE__*/React.createElement("svg", {
      viewBox: "0 0 16 16"
    }, /*#__PURE__*/React.createElement("polyline", {
      points: "3,6 8,11 13,6"
    })))), /*#__PURE__*/React.createElement("div", {
      className: "sw-acc-panel"
    }, /*#__PURE__*/React.createElement("div", {
      className: "sw-acc-panel__inner"
    }, /*#__PURE__*/React.createElement("div", {
      className: "sw-acc-body"
    }, it.content))));
  }));
}
Object.assign(__ds_scope, { Accordion });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/data-display/Accordion.jsx", error: String((e && e.message) || e) }); }

// components/data-display/Avatar.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-avatar{display:inline-flex;align-items:center;justify-content:center;flex-shrink:0;
  border-radius:var(--radius-full);background:var(--ink-200);color:var(--ink-800);
  font-family:var(--font-mono);font-weight:var(--weight-medium);text-transform:uppercase;
  letter-spacing:-0.01em;overflow:hidden;border:var(--border-thin) solid var(--border-subtle);}
.sw-avatar img{width:100%;height:100%;object-fit:cover;}
.sw-avatar--xs{width:24px;height:24px;font-size:10px;}
.sw-avatar--sm{width:32px;height:32px;font-size:12px;}
.sw-avatar--md{width:40px;height:40px;font-size:14px;}
.sw-avatar--lg{width:52px;height:52px;font-size:18px;}
.sw-avatar--square{border-radius:var(--radius-md);}
.sw-avatar--validator{background:var(--slate-100);color:var(--slate-600);}
.sw-avatargroup{display:inline-flex;}
.sw-avatargroup .sw-avatar{margin-left:-8px;box-shadow:0 0 0 2px var(--surface-base);}
.sw-avatargroup .sw-avatar:first-child{margin-left:0;}
.sw-avatargroup__more{margin-left:-8px;box-shadow:0 0 0 2px var(--surface-base);
  background:var(--surface-sunken);color:var(--text-muted);}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-avatar-css")) {
  const s = document.createElement("style");
  s.id = "sworn-avatar-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}
function initials(name = "") {
  const parts = name.trim().split(/\s+/);
  if (parts.length === 1) return parts[0].slice(0, 2);
  return (parts[0][0] || "") + (parts[parts.length - 1][0] || "");
}

/**
 * SWORN Avatar — identity token for validators and accounts. Shows an image,
 * initials from `name`, or a monospace hash fragment. `validator` tint reads
 * as a network participant.
 */
function Avatar({
  name,
  src,
  hash,
  size = "md",
  square = false,
  validator = false,
  className = "",
  ...rest
}) {
  const cls = ["sw-avatar", `sw-avatar--${size}`, square ? "sw-avatar--square" : "", validator ? "sw-avatar--validator" : "", className].filter(Boolean).join(" ");
  const label = hash ? hash.slice(2, 4) : name ? initials(name) : "?";
  return /*#__PURE__*/React.createElement("span", _extends({
    className: cls,
    title: name || hash
  }, rest), src ? /*#__PURE__*/React.createElement("img", {
    src: src,
    alt: name || ""
  }) : label);
}

/** Overlapping stack of avatars with a "+N" overflow token. */
function AvatarGroup({
  children,
  max = 4,
  size = "md"
}) {
  const items = React.Children.toArray(children);
  const shown = items.slice(0, max);
  const extra = items.length - shown.length;
  return /*#__PURE__*/React.createElement("span", {
    className: "sw-avatargroup"
  }, shown, extra > 0 && /*#__PURE__*/React.createElement("span", {
    className: `sw-avatar sw-avatar--${size} sw-avatargroup__more`
  }, "+", extra));
}
Object.assign(__ds_scope, { Avatar, AvatarGroup });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/data-display/Avatar.jsx", error: String((e && e.message) || e) }); }

// components/data-display/Badge.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-badge{display:inline-flex;align-items:center;gap:5px;font-family:var(--font-sans);
  font-size:var(--text-caption);font-weight:var(--weight-medium);line-height:1;
  padding:4px 9px;border-radius:var(--radius-full);border:var(--border-thin) solid transparent;white-space:nowrap;}
.sw-badge--mono{font-family:var(--font-mono);letter-spacing:0.02em;text-transform:none;}
.sw-badge__dot{width:6px;height:6px;border-radius:50%;background:currentColor;flex-shrink:0;}
.sw-badge--neutral{color:var(--status-neutral-fg);background:var(--status-neutral-bg);border-color:var(--status-neutral-border);}
.sw-badge--success{color:var(--status-success-fg);background:var(--status-success-bg);border-color:var(--status-success-border);}
.sw-badge--error{color:var(--status-error-fg);background:var(--status-error-bg);border-color:var(--status-error-border);}
.sw-badge--warning{color:var(--status-warning-fg);background:var(--status-warning-bg);border-color:var(--status-warning-border);}
.sw-badge--info{color:var(--status-info-fg);background:var(--status-info-bg);border-color:var(--status-info-border);}
.sw-badge--bond{color:var(--bond-fg);background:var(--bond-bg);border-color:var(--bronze-400);}
.sw-badge--solid{color:var(--paper);border-color:transparent;}
.sw-badge--solid.sw-badge--neutral{background:var(--ink-700);}
.sw-badge--solid.sw-badge--success{background:var(--status-success);}
.sw-badge--solid.sw-badge--error{background:var(--status-error);}
.sw-badge--solid.sw-badge--warning{background:var(--status-warning);}
.sw-badge--solid.sw-badge--info{background:var(--status-info);}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-badge-css")) {
  const s = document.createElement("style");
  s.id = "sworn-badge-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN Badge — a compact status pill. Tone maps to the semantic palette
 * (success=pine, error=brick, warning=ochre, info=slate, bond=bronze).
 * Use `dot` for a status indicator and `mono` for protocol values.
 */
function Badge({
  children,
  tone = "neutral",
  solid = false,
  dot = false,
  mono = false,
  className = "",
  ...rest
}) {
  const cls = ["sw-badge", `sw-badge--${tone}`, solid ? "sw-badge--solid" : "", mono ? "sw-badge--mono" : "", className].filter(Boolean).join(" ");
  return /*#__PURE__*/React.createElement("span", _extends({
    className: cls
  }, rest), dot && /*#__PURE__*/React.createElement("span", {
    className: "sw-badge__dot",
    "aria-hidden": "true"
  }), children);
}
Object.assign(__ds_scope, { Badge });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/data-display/Badge.jsx", error: String((e && e.message) || e) }); }

// components/data-display/Card.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-card{background:var(--surface-card);border:var(--border-thin) solid var(--border-default);
  border-radius:var(--radius-lg);font-family:var(--font-sans);color:var(--text-primary);
  transition:border-color var(--duration-fast) var(--ease-standard),box-shadow var(--duration-fast) var(--ease-standard);}
.sw-card--flat{box-shadow:none;}
.sw-card--raised{box-shadow:var(--shadow-sm);}
.sw-card--elevated{box-shadow:var(--shadow-md);}
.sw-card--interactive{cursor:pointer;}
.sw-card--interactive:hover{border-color:var(--border-strong);box-shadow:var(--shadow-md);}
.sw-card--accent{border-color:var(--clay-300);background:var(--surface-accent);}
.sw-card--pad-sm{padding:var(--space-4);}
.sw-card--pad-md{padding:var(--space-5);}
.sw-card--pad-lg{padding:var(--space-6);}
.sw-card__header{display:flex;align-items:flex-start;justify-content:space-between;gap:var(--space-4);
  margin-bottom:var(--space-4);}
.sw-card__title{font-size:var(--text-h5);font-weight:var(--weight-semibold);line-height:1.3;letter-spacing:-0.01em;}
.sw-card__eyebrow{font-size:var(--text-label);font-weight:var(--weight-semibold);letter-spacing:var(--tracking-label);
  text-transform:uppercase;color:var(--text-muted);margin-bottom:var(--space-1);}
.sw-card__desc{font-size:var(--text-sm);color:var(--text-secondary);margin-top:2px;}
.sw-card__footer{margin-top:var(--space-4);padding-top:var(--space-4);border-top:var(--border-thin) solid var(--divider);
  display:flex;align-items:center;gap:var(--space-3);}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-card-css")) {
  const s = document.createElement("style");
  s.id = "sworn-card-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN Card — the primary surface container. Flat by default (border only);
 * opt into raised/elevated shadow. Optional header (eyebrow/title/desc + action)
 * and footer regions.
 */
function Card({
  children,
  title,
  eyebrow,
  description,
  action,
  footer,
  elevation = "flat",
  accent = false,
  interactive = false,
  padding = "md",
  className = "",
  ...rest
}) {
  const cls = ["sw-card", `sw-card--${elevation}`, `sw-card--pad-${padding}`, accent ? "sw-card--accent" : "", interactive ? "sw-card--interactive" : "", className].filter(Boolean).join(" ");
  const hasHeader = title || eyebrow || description || action;
  return /*#__PURE__*/React.createElement("div", _extends({
    className: cls
  }, rest), hasHeader && /*#__PURE__*/React.createElement("div", {
    className: "sw-card__header"
  }, /*#__PURE__*/React.createElement("div", null, eyebrow && /*#__PURE__*/React.createElement("div", {
    className: "sw-card__eyebrow"
  }, eyebrow), title && /*#__PURE__*/React.createElement("div", {
    className: "sw-card__title"
  }, title), description && /*#__PURE__*/React.createElement("div", {
    className: "sw-card__desc"
  }, description)), action && /*#__PURE__*/React.createElement("div", null, action)), children, footer && /*#__PURE__*/React.createElement("div", {
    className: "sw-card__footer"
  }, footer));
}
Object.assign(__ds_scope, { Card });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/data-display/Card.jsx", error: String((e && e.message) || e) }); }

// components/data-display/EmptyState.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-empty{display:flex;flex-direction:column;align-items:center;text-align:center;
  padding:var(--space-8) var(--space-6);font-family:var(--font-sans);
  border:var(--border-thin) dashed var(--border-strong);border-radius:var(--radius-lg);
  background:var(--surface-card);}
.sw-empty__icon{display:flex;align-items:center;justify-content:center;width:48px;height:48px;
  border-radius:var(--radius-md);background:var(--surface-sunken);color:var(--text-muted);
  margin-bottom:var(--space-4);}
.sw-empty__title{font-size:var(--text-h5);font-weight:var(--weight-semibold);color:var(--text-primary);}
.sw-empty__desc{font-size:var(--text-sm);color:var(--text-secondary);margin-top:var(--space-2);max-width:44ch;line-height:1.55;}
.sw-empty__actions{display:flex;gap:var(--space-3);margin-top:var(--space-5);}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-empty-css")) {
  const s = document.createElement("style");
  s.id = "sworn-empty-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN EmptyState — a calm placeholder for zero-data views (no disputes yet,
 * no evidence, empty search). Dashed surface, muted icon, one clear action.
 */
function EmptyState({
  icon,
  title,
  description,
  actions,
  className = "",
  ...rest
}) {
  return /*#__PURE__*/React.createElement("div", _extends({
    className: ["sw-empty", className].filter(Boolean).join(" ")
  }, rest), icon && /*#__PURE__*/React.createElement("div", {
    className: "sw-empty__icon",
    "aria-hidden": "true"
  }, icon), title && /*#__PURE__*/React.createElement("div", {
    className: "sw-empty__title"
  }, title), description && /*#__PURE__*/React.createElement("div", {
    className: "sw-empty__desc"
  }, description), actions && /*#__PURE__*/React.createElement("div", {
    className: "sw-empty__actions"
  }, actions));
}
Object.assign(__ds_scope, { EmptyState });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/data-display/EmptyState.jsx", error: String((e && e.message) || e) }); }

// components/data-display/Stat.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-stat{display:flex;flex-direction:column;gap:var(--space-1);font-family:var(--font-sans);}
.sw-stat__label{font-size:var(--text-label);font-weight:var(--weight-semibold);letter-spacing:var(--tracking-label);
  text-transform:uppercase;color:var(--text-muted);}
.sw-stat__value{font-family:var(--font-mono);font-size:var(--text-h3);font-weight:var(--weight-medium);
  color:var(--text-primary);line-height:1.1;letter-spacing:-0.01em;font-variant-numeric:tabular-nums;}
.sw-stat__value--sm{font-size:var(--text-h5);}
.sw-stat__row{display:flex;align-items:baseline;gap:var(--space-2);}
.sw-stat__unit{font-family:var(--font-mono);font-size:var(--text-sm);color:var(--text-muted);}
.sw-stat__delta{display:inline-flex;align-items:center;gap:3px;font-size:var(--text-caption);
  font-weight:var(--weight-medium);font-family:var(--font-mono);}
.sw-stat__delta--up{color:var(--status-success-fg);}
.sw-stat__delta--down{color:var(--status-error-fg);}
.sw-stat__delta--flat{color:var(--text-muted);}
.sw-stat__caption{font-size:var(--text-caption);color:var(--text-muted);}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-stat-css")) {
  const s = document.createElement("style");
  s.id = "sworn-stat-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN Stat — a protocol metric readout. Mono value, uppercase label,
 * optional unit, directional delta, and caption. The workhorse for
 * dashboards (bonds custodied, finalization rate, etc.).
 */
function Stat({
  label,
  value,
  unit,
  delta,
  direction = "flat",
  caption,
  size = "md",
  className = "",
  ...rest
}) {
  const arrow = direction === "up" ? "▲" : direction === "down" ? "▼" : "→";
  return /*#__PURE__*/React.createElement("div", _extends({
    className: ["sw-stat", className].filter(Boolean).join(" ")
  }, rest), label && /*#__PURE__*/React.createElement("span", {
    className: "sw-stat__label"
  }, label), /*#__PURE__*/React.createElement("div", {
    className: "sw-stat__row"
  }, /*#__PURE__*/React.createElement("span", {
    className: ["sw-stat__value", size === "sm" ? "sw-stat__value--sm" : ""].filter(Boolean).join(" ")
  }, value), unit && /*#__PURE__*/React.createElement("span", {
    className: "sw-stat__unit"
  }, unit), delta && /*#__PURE__*/React.createElement("span", {
    className: `sw-stat__delta sw-stat__delta--${direction}`
  }, arrow, " ", delta)), caption && /*#__PURE__*/React.createElement("span", {
    className: "sw-stat__caption"
  }, caption));
}
Object.assign(__ds_scope, { Stat });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/data-display/Stat.jsx", error: String((e && e.message) || e) }); }

// components/data-display/Table.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-table-wrap{width:100%;overflow-x:auto;border:var(--border-thin) solid var(--border-default);
  border-radius:var(--radius-lg);background:var(--surface-card);}
.sw-table{width:100%;border-collapse:collapse;font-family:var(--font-sans);font-size:var(--text-sm);}
.sw-table thead th{text-align:left;font-size:var(--text-label);font-weight:var(--weight-semibold);
  letter-spacing:var(--tracking-label);text-transform:uppercase;color:var(--text-muted);
  padding:11px 16px;border-bottom:var(--border-thin) solid var(--border-default);white-space:nowrap;
  background:var(--surface-sunken);}
.sw-table tbody td{padding:12px 16px;border-bottom:var(--border-thin) solid var(--divider);color:var(--text-secondary);vertical-align:middle;}
.sw-table tbody tr:last-child td{border-bottom:none;}
.sw-table tbody tr{transition:background var(--duration-fast) var(--ease-standard);}
.sw-table--hover tbody tr:hover{background:var(--surface-hover);}
.sw-table__num{text-align:right;font-family:var(--font-mono);font-variant-numeric:tabular-nums;color:var(--text-primary);}
.sw-table__mono{font-family:var(--font-mono);letter-spacing:var(--tracking-mono);color:var(--text-primary);}
.sw-table--compact thead th{padding:8px 12px;}
.sw-table--compact tbody td{padding:8px 12px;}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-table-css")) {
  const s = document.createElement("style");
  s.id = "sworn-table-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN Table — a data table with SWORN chrome. Pass `columns`
 * ({key,header,align,mono,render}) and `rows` (objects). Numeric and mono
 * columns get tabular alignment automatically. Or pass <thead>/<tbody> children.
 */
function Table({
  columns,
  rows,
  hover = true,
  compact = false,
  className = "",
  children,
  ...rest
}) {
  const cls = ["sw-table", hover ? "sw-table--hover" : "", compact ? "sw-table--compact" : "", className].filter(Boolean).join(" ");
  if (children) {
    return /*#__PURE__*/React.createElement("div", {
      className: "sw-table-wrap"
    }, /*#__PURE__*/React.createElement("table", _extends({
      className: cls
    }, rest), children));
  }
  return /*#__PURE__*/React.createElement("div", {
    className: "sw-table-wrap"
  }, /*#__PURE__*/React.createElement("table", _extends({
    className: cls
  }, rest), /*#__PURE__*/React.createElement("thead", null, /*#__PURE__*/React.createElement("tr", null, columns.map(c => /*#__PURE__*/React.createElement("th", {
    key: c.key,
    style: {
      textAlign: c.align === "right" ? "right" : "left"
    }
  }, c.header)))), /*#__PURE__*/React.createElement("tbody", null, rows.map((row, i) => /*#__PURE__*/React.createElement("tr", {
    key: row.id ?? i
  }, columns.map(c => {
    const raw = row[c.key];
    const content = c.render ? c.render(raw, row) : raw;
    const tdCls = c.align === "right" || c.num ? "sw-table__num" : c.mono ? "sw-table__mono" : "";
    return /*#__PURE__*/React.createElement("td", {
      key: c.key,
      className: tdCls
    }, content);
  }))))));
}
Object.assign(__ds_scope, { Table });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/data-display/Table.jsx", error: String((e && e.message) || e) }); }

// components/data-display/Tag.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-tag{display:inline-flex;align-items:center;gap:6px;font-family:var(--font-mono);
  font-size:var(--text-caption);letter-spacing:var(--tracking-mono);color:var(--text-secondary);
  background:var(--surface-sunken);border:var(--border-thin) solid var(--border-subtle);
  border-radius:var(--radius-sm);padding:3px 8px;white-space:nowrap;}
.sw-tag--removable{padding-right:4px;}
.sw-tag__x{display:inline-flex;align-items:center;justify-content:center;width:16px;height:16px;
  border-radius:var(--radius-xs);color:var(--text-muted);cursor:pointer;border:none;background:transparent;
  transition:background var(--duration-fast),color var(--duration-fast);}
.sw-tag__x:hover{background:var(--surface-active);color:var(--text-primary);}
.sw-tag__x svg{width:10px;height:10px;stroke:currentColor;stroke-width:2;fill:none;stroke-linecap:round;}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-tag-css")) {
  const s = document.createElement("style");
  s.id = "sworn-tag-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN Tag — a monospace metadata chip for IDs, filters, and protocol
 * attributes. Optionally removable.
 */
function Tag({
  children,
  onRemove,
  className = "",
  ...rest
}) {
  const cls = ["sw-tag", onRemove ? "sw-tag--removable" : "", className].filter(Boolean).join(" ");
  return /*#__PURE__*/React.createElement("span", _extends({
    className: cls
  }, rest), children, onRemove && /*#__PURE__*/React.createElement("button", {
    type: "button",
    className: "sw-tag__x",
    onClick: onRemove,
    "aria-label": "Remove"
  }, /*#__PURE__*/React.createElement("svg", {
    viewBox: "0 0 10 10"
  }, /*#__PURE__*/React.createElement("path", {
    d: "M1.5,1.5 L8.5,8.5 M8.5,1.5 L1.5,8.5"
  }))));
}
Object.assign(__ds_scope, { Tag });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/data-display/Tag.jsx", error: String((e && e.message) || e) }); }

// components/data-display/Tooltip.jsx
try { (() => {
const CSS = `
.sw-tip{position:relative;display:inline-flex;}
.sw-tip__bubble{position:absolute;z-index:var(--z-tooltip);bottom:calc(100% + 8px);left:50%;
  transform:translateX(-50%) translateY(4px);background:var(--ink-900);color:var(--ink-100);
  font-family:var(--font-sans);font-size:var(--text-caption);line-height:1.4;padding:6px 10px;
  border-radius:var(--radius-sm);white-space:nowrap;max-width:260px;box-shadow:var(--shadow-lg);
  opacity:0;pointer-events:none;transition:opacity var(--duration-fast) var(--ease-standard),transform var(--duration-fast) var(--ease-out);}
.sw-tip__bubble--mono{font-family:var(--font-mono);letter-spacing:var(--tracking-mono);}
.sw-tip:hover .sw-tip__bubble,.sw-tip:focus-within .sw-tip__bubble{opacity:1;transform:translateX(-50%) translateY(0);}
.sw-tip__arrow{position:absolute;top:100%;left:50%;transform:translateX(-50%);
  border:5px solid transparent;border-top-color:var(--ink-900);}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-tooltip-css")) {
  const s = document.createElement("style");
  s.id = "sworn-tooltip-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN Tooltip — a small espresso label on hover/focus. Wraps its trigger
 * children; pass the label via `content`.
 */
function Tooltip({
  content,
  mono = false,
  children,
  className = ""
}) {
  return /*#__PURE__*/React.createElement("span", {
    className: ["sw-tip", className].filter(Boolean).join(" "),
    tabIndex: 0
  }, children, /*#__PURE__*/React.createElement("span", {
    className: ["sw-tip__bubble", mono ? "sw-tip__bubble--mono" : ""].filter(Boolean).join(" "),
    role: "tooltip"
  }, content, /*#__PURE__*/React.createElement("span", {
    className: "sw-tip__arrow",
    "aria-hidden": "true"
  })));
}
Object.assign(__ds_scope, { Tooltip });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/data-display/Tooltip.jsx", error: String((e && e.message) || e) }); }

// components/feedback/Alert.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-alert{display:flex;gap:var(--space-3);padding:14px 16px;border-radius:var(--radius-md);
  border:var(--border-thin) solid;font-family:var(--font-sans);background:var(--surface-card);}
.sw-alert__icon{flex-shrink:0;margin-top:1px;display:flex;}
.sw-alert__icon svg{width:18px;height:18px;stroke:currentColor;stroke-width:1.75;fill:none;stroke-linecap:round;stroke-linejoin:round;}
.sw-alert__body{display:flex;flex-direction:column;gap:2px;min-width:0;}
.sw-alert__title{font-size:var(--text-sm);font-weight:var(--weight-semibold);color:var(--text-primary);}
.sw-alert__msg{font-size:var(--text-sm);color:var(--text-secondary);line-height:1.5;}
.sw-alert__close{margin-left:auto;flex-shrink:0;background:transparent;border:none;cursor:pointer;
  color:var(--text-muted);padding:2px;border-radius:var(--radius-xs);}
.sw-alert__close:hover{color:var(--text-primary);background:var(--surface-hover);}
.sw-alert--info{border-color:var(--status-info-border);background:var(--status-info-bg);}
.sw-alert--info .sw-alert__icon{color:var(--status-info);}
.sw-alert--success{border-color:var(--status-success-border);background:var(--status-success-bg);}
.sw-alert--success .sw-alert__icon{color:var(--status-success);}
.sw-alert--warning{border-color:var(--status-warning-border);background:var(--status-warning-bg);}
.sw-alert--warning .sw-alert__icon{color:var(--status-warning);}
.sw-alert--error{border-color:var(--status-error-border);background:var(--status-error-bg);}
.sw-alert--error .sw-alert__icon{color:var(--status-error);}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-alert-css")) {
  const s = document.createElement("style");
  s.id = "sworn-alert-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}
const ICONS = {
  info: /*#__PURE__*/React.createElement("polyline", {
    points: "9,9 9,13 9,9 12,9 12,13"
  })
};
function Glyph({
  tone
}) {
  switch (tone) {
    case "success":
      return /*#__PURE__*/React.createElement("svg", {
        viewBox: "0 0 24 24"
      }, /*#__PURE__*/React.createElement("circle", {
        cx: "12",
        cy: "12",
        r: "9"
      }), /*#__PURE__*/React.createElement("polyline", {
        points: "8.5,12.5 11,15 16,9.5"
      }));
    case "warning":
      return /*#__PURE__*/React.createElement("svg", {
        viewBox: "0 0 24 24"
      }, /*#__PURE__*/React.createElement("path", {
        d: "M12 3 L22 20 L2 20 Z"
      }), /*#__PURE__*/React.createElement("line", {
        x1: "12",
        y1: "10",
        x2: "12",
        y2: "14"
      }), /*#__PURE__*/React.createElement("circle", {
        cx: "12",
        cy: "17",
        r: "0.6"
      }));
    case "error":
      return /*#__PURE__*/React.createElement("svg", {
        viewBox: "0 0 24 24"
      }, /*#__PURE__*/React.createElement("circle", {
        cx: "12",
        cy: "12",
        r: "9"
      }), /*#__PURE__*/React.createElement("line", {
        x1: "9",
        y1: "9",
        x2: "15",
        y2: "15"
      }), /*#__PURE__*/React.createElement("line", {
        x1: "15",
        y1: "9",
        x2: "9",
        y2: "15"
      }));
    default:
      return /*#__PURE__*/React.createElement("svg", {
        viewBox: "0 0 24 24"
      }, /*#__PURE__*/React.createElement("circle", {
        cx: "12",
        cy: "12",
        r: "9"
      }), /*#__PURE__*/React.createElement("line", {
        x1: "12",
        y1: "11",
        x2: "12",
        y2: "16"
      }), /*#__PURE__*/React.createElement("circle", {
        cx: "12",
        cy: "8",
        r: "0.6"
      }));
  }
}

/**
 * SWORN Alert — an inline status message with tone icon, title, and optional
 * dismiss. Toned by the semantic palette. For transient notifications use Toast.
 */
function Alert({
  tone = "info",
  title,
  children,
  onClose,
  className = "",
  ...rest
}) {
  return /*#__PURE__*/React.createElement("div", _extends({
    className: ["sw-alert", `sw-alert--${tone}`, className].filter(Boolean).join(" "),
    role: tone === "error" ? "alert" : "status"
  }, rest), /*#__PURE__*/React.createElement("span", {
    className: "sw-alert__icon",
    "aria-hidden": "true"
  }, /*#__PURE__*/React.createElement(Glyph, {
    tone: tone
  })), /*#__PURE__*/React.createElement("div", {
    className: "sw-alert__body"
  }, title && /*#__PURE__*/React.createElement("span", {
    className: "sw-alert__title"
  }, title), children && /*#__PURE__*/React.createElement("span", {
    className: "sw-alert__msg"
  }, children)), onClose && /*#__PURE__*/React.createElement("button", {
    type: "button",
    className: "sw-alert__close",
    "aria-label": "Dismiss",
    onClick: onClose
  }, /*#__PURE__*/React.createElement("svg", {
    viewBox: "0 0 16 16",
    width: "15",
    height: "15",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: "1.75",
    strokeLinecap: "round"
  }, /*#__PURE__*/React.createElement("path", {
    d: "M3,3 L13,13 M13,3 L3,13"
  }))));
}
Object.assign(__ds_scope, { Alert });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/feedback/Alert.jsx", error: String((e && e.message) || e) }); }

// components/feedback/Dialog.jsx
try { (() => {
const CSS = `
.sw-dialog__scrim{position:fixed;inset:0;z-index:var(--z-modal);background:rgba(33,27,23,0.42);
  backdrop-filter:blur(2px);display:flex;align-items:center;justify-content:center;padding:24px;
  animation:sw-scrim-in var(--duration-base) var(--ease-standard);}
.sw-dialog{background:var(--surface-raised);border:var(--border-thin) solid var(--border-default);
  border-radius:var(--radius-lg);box-shadow:var(--shadow-xl);width:100%;max-width:440px;
  font-family:var(--font-sans);animation:sw-dialog-in var(--duration-base) var(--ease-out);}
.sw-dialog--lg{max-width:640px;}
.sw-dialog__head{display:flex;align-items:flex-start;gap:var(--space-3);padding:20px 20px 0;}
.sw-dialog__icon{flex-shrink:0;width:36px;height:36px;border-radius:var(--radius-md);display:flex;
  align-items:center;justify-content:center;background:var(--surface-sunken);color:var(--text-secondary);}
.sw-dialog__icon--danger{background:var(--status-error-bg);color:var(--status-error);}
.sw-dialog__titles{flex:1;min-width:0;}
.sw-dialog__title{font-size:var(--text-h5);font-weight:var(--weight-semibold);color:var(--text-primary);line-height:1.3;}
.sw-dialog__desc{font-size:var(--text-sm);color:var(--text-secondary);line-height:1.55;margin-top:4px;}
.sw-dialog__close{margin-left:auto;background:transparent;border:none;cursor:pointer;color:var(--text-muted);padding:4px;border-radius:var(--radius-xs);}
.sw-dialog__close:hover{color:var(--text-primary);background:var(--surface-hover);}
.sw-dialog__body{padding:14px 20px 0;font-size:var(--text-sm);color:var(--text-secondary);line-height:1.6;}
.sw-dialog__foot{display:flex;justify-content:flex-end;gap:var(--space-3);padding:20px;margin-top:4px;}
@keyframes sw-scrim-in{from{opacity:0;}to{opacity:1;}}
@keyframes sw-dialog-in{from{opacity:0;transform:translateY(8px) scale(0.98);}to{opacity:1;transform:none;}}
@media (prefers-reduced-motion:reduce){.sw-dialog,.sw-dialog__scrim{animation:none;}}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-dialog-css")) {
  const s = document.createElement("style");
  s.id = "sworn-dialog-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN Dialog — a modal for confirmations and focused tasks. Controlled via
 * `open`; renders a scrim that closes on backdrop click or Esc. `danger` tints
 * the icon for destructive confirmations (e.g. slashing a bond).
 */
function Dialog({
  open,
  onClose,
  title,
  description,
  icon,
  danger = false,
  size = "md",
  footer,
  children
}) {
  React.useEffect(() => {
    if (!open) return;
    const onKey = e => {
      if (e.key === "Escape") onClose && onClose();
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open, onClose]);
  if (!open) return null;
  return /*#__PURE__*/React.createElement("div", {
    className: "sw-dialog__scrim",
    onMouseDown: e => {
      if (e.target === e.currentTarget) onClose && onClose();
    }
  }, /*#__PURE__*/React.createElement("div", {
    className: ["sw-dialog", size === "lg" ? "sw-dialog--lg" : ""].filter(Boolean).join(" "),
    role: "dialog",
    "aria-modal": "true",
    "aria-label": typeof title === "string" ? title : undefined
  }, /*#__PURE__*/React.createElement("div", {
    className: "sw-dialog__head"
  }, icon && /*#__PURE__*/React.createElement("div", {
    className: ["sw-dialog__icon", danger ? "sw-dialog__icon--danger" : ""].filter(Boolean).join(" ")
  }, icon), /*#__PURE__*/React.createElement("div", {
    className: "sw-dialog__titles"
  }, title && /*#__PURE__*/React.createElement("div", {
    className: "sw-dialog__title"
  }, title), description && /*#__PURE__*/React.createElement("div", {
    className: "sw-dialog__desc"
  }, description)), /*#__PURE__*/React.createElement("button", {
    type: "button",
    className: "sw-dialog__close",
    "aria-label": "Close",
    onClick: onClose
  }, /*#__PURE__*/React.createElement("svg", {
    viewBox: "0 0 16 16",
    width: "16",
    height: "16",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: "1.75",
    strokeLinecap: "round"
  }, /*#__PURE__*/React.createElement("path", {
    d: "M3,3 L13,13 M13,3 L3,13"
  })))), children && /*#__PURE__*/React.createElement("div", {
    className: "sw-dialog__body"
  }, children), footer && /*#__PURE__*/React.createElement("div", {
    className: "sw-dialog__foot"
  }, footer)));
}
Object.assign(__ds_scope, { Dialog });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/feedback/Dialog.jsx", error: String((e && e.message) || e) }); }

// components/feedback/ProgressBar.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-progress{display:flex;flex-direction:column;gap:6px;font-family:var(--font-sans);width:100%;}
.sw-progress__top{display:flex;justify-content:space-between;align-items:baseline;font-size:var(--text-caption);}
.sw-progress__label{color:var(--text-secondary);font-weight:var(--weight-medium);}
.sw-progress__val{font-family:var(--font-mono);color:var(--text-muted);font-variant-numeric:tabular-nums;}
.sw-progress__track{height:6px;border-radius:var(--radius-full);background:var(--ink-200);overflow:hidden;}
.sw-progress__fill{height:100%;border-radius:var(--radius-full);background:var(--action-primary);
  transition:width var(--duration-slow) var(--ease-out);}
.sw-progress--success .sw-progress__fill{background:var(--status-success);}
.sw-progress--warning .sw-progress__fill{background:var(--status-warning);}
.sw-progress--bond .sw-progress__fill{background:var(--bond);}
.sw-progress--indeterminate .sw-progress__fill{width:35% !important;animation:sw-prog 1.2s var(--ease-in-out) infinite;}
@keyframes sw-prog{0%{transform:translateX(-120%);}100%{transform:translateX(320%);}}
@media (prefers-reduced-motion:reduce){.sw-progress--indeterminate .sw-progress__fill{animation-duration:2.4s;}}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-progress-css")) {
  const s = document.createElement("style");
  s.id = "sworn-progress-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN ProgressBar — a determinate or indeterminate progress track. Use for
 * challenge-window countdowns, consensus rounds, and upload/relay progress.
 */
function ProgressBar({
  value = 0,
  max = 100,
  label,
  showValue = false,
  tone = "default",
  indeterminate = false,
  className = "",
  ...rest
}) {
  const pct = Math.max(0, Math.min(100, value / max * 100));
  const cls = ["sw-progress", tone !== "default" ? `sw-progress--${tone}` : "", indeterminate ? "sw-progress--indeterminate" : "", className].filter(Boolean).join(" ");
  return /*#__PURE__*/React.createElement("div", _extends({
    className: cls
  }, rest), (label || showValue) && /*#__PURE__*/React.createElement("div", {
    className: "sw-progress__top"
  }, label && /*#__PURE__*/React.createElement("span", {
    className: "sw-progress__label"
  }, label), showValue && !indeterminate && /*#__PURE__*/React.createElement("span", {
    className: "sw-progress__val"
  }, Math.round(pct), "%")), /*#__PURE__*/React.createElement("div", {
    className: "sw-progress__track",
    role: "progressbar",
    "aria-valuenow": indeterminate ? undefined : Math.round(pct),
    "aria-valuemin": 0,
    "aria-valuemax": 100
  }, /*#__PURE__*/React.createElement("div", {
    className: "sw-progress__fill",
    style: {
      width: indeterminate ? undefined : `${pct}%`
    }
  })));
}
Object.assign(__ds_scope, { ProgressBar });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/feedback/ProgressBar.jsx", error: String((e && e.message) || e) }); }

// components/feedback/Skeleton.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-skel{display:block;background:linear-gradient(90deg,var(--ink-100) 25%,var(--ink-75) 37%,var(--ink-100) 63%);
  background-size:400% 100%;animation:sw-skel 1.4s ease-in-out infinite;border-radius:var(--radius-sm);}
.sw-skel--text{height:0.72em;border-radius:var(--radius-xs);margin:0.18em 0;}
.sw-skel--circle{border-radius:var(--radius-full);}
@keyframes sw-skel{0%{background-position:100% 0;}100%{background-position:0 0;}}
@media (prefers-reduced-motion:reduce){.sw-skel{animation:none;opacity:0.7;}}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-skeleton-css")) {
  const s = document.createElement("style");
  s.id = "sworn-skeleton-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN Skeleton — a warm loading placeholder. Use `variant="text"` with
 * `lines` for paragraphs, `circle` for avatars, or set width/height directly.
 */
function Skeleton({
  variant = "rect",
  width,
  height,
  lines = 1,
  radius,
  className = "",
  style,
  ...rest
}) {
  if (variant === "text" && lines > 1) {
    return /*#__PURE__*/React.createElement("span", {
      className: className,
      style: {
        display: "block",
        ...style
      }
    }, Array.from({
      length: lines
    }).map((_, i) => /*#__PURE__*/React.createElement("span", {
      key: i,
      className: "sw-skel sw-skel--text",
      style: {
        width: i === lines - 1 ? "70%" : "100%"
      }
    })));
  }
  const cls = ["sw-skel", variant === "text" ? "sw-skel--text" : "", variant === "circle" ? "sw-skel--circle" : "", className].filter(Boolean).join(" ");
  return /*#__PURE__*/React.createElement("span", _extends({
    className: cls,
    style: {
      width,
      height,
      borderRadius: radius,
      ...style
    }
  }, rest));
}
Object.assign(__ds_scope, { Skeleton });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/feedback/Skeleton.jsx", error: String((e && e.message) || e) }); }

// components/feedback/Spinner.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-spinner{display:inline-block;border-radius:50%;border-style:solid;border-color:var(--ink-200);
  border-right-color:var(--action-primary);animation:sw-spin 0.62s linear infinite;}
.sw-spinner--accent{border-color:var(--clay-100);border-right-color:var(--action-accent);}
.sw-spinner--muted{border-color:var(--ink-150);border-right-color:var(--text-muted);}
@keyframes sw-spin{to{transform:rotate(360deg);}}
@media (prefers-reduced-motion:reduce){.sw-spinner{animation-duration:1.4s;}}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-spinner-css")) {
  const s = document.createElement("style");
  s.id = "sworn-spinner-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}
const SIZES = {
  sm: [16, 2],
  md: [22, 2.5],
  lg: [32, 3]
};

/**
 * SWORN Spinner — a minimal determinate-motion loader for pending consensus
 * and in-flight actions. Deterministic constant spin, no easing flourish.
 */
function Spinner({
  size = "md",
  tone = "default",
  label = "Loading",
  className = "",
  ...rest
}) {
  const [px, bw] = typeof size === "number" ? [size, Math.max(2, size / 11)] : SIZES[size] || SIZES.md;
  const cls = ["sw-spinner", tone !== "default" ? `sw-spinner--${tone}` : "", className].filter(Boolean).join(" ");
  return /*#__PURE__*/React.createElement("span", _extends({
    className: cls,
    role: "status",
    "aria-label": label,
    style: {
      width: px,
      height: px,
      borderWidth: bw
    }
  }, rest));
}
Object.assign(__ds_scope, { Spinner });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/feedback/Spinner.jsx", error: String((e && e.message) || e) }); }

// components/feedback/Toast.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-toast{display:flex;gap:var(--space-3);align-items:flex-start;width:340px;max-width:calc(100vw - 32px);
  padding:13px 14px;border-radius:var(--radius-md);background:var(--surface-raised);
  border:var(--border-thin) solid var(--border-default);box-shadow:var(--shadow-lg);
  font-family:var(--font-sans);}
.sw-toast__accent{width:3px;align-self:stretch;border-radius:var(--radius-full);flex-shrink:0;background:var(--ink-400);}
.sw-toast--success .sw-toast__accent{background:var(--status-success);}
.sw-toast--error .sw-toast__accent{background:var(--status-error);}
.sw-toast--warning .sw-toast__accent{background:var(--status-warning);}
.sw-toast--info .sw-toast__accent{background:var(--status-info);}
.sw-toast__body{display:flex;flex-direction:column;gap:2px;min-width:0;flex:1;}
.sw-toast__title{font-size:var(--text-sm);font-weight:var(--weight-semibold);color:var(--text-primary);}
.sw-toast__msg{font-size:var(--text-caption);color:var(--text-secondary);line-height:1.45;}
.sw-toast__close{background:transparent;border:none;cursor:pointer;color:var(--text-muted);padding:2px;border-radius:var(--radius-xs);flex-shrink:0;}
.sw-toast__close:hover{color:var(--text-primary);}
.sw-toaster{position:fixed;bottom:20px;right:20px;z-index:var(--z-toast);display:flex;flex-direction:column;gap:10px;align-items:flex-end;}
.sw-toast{animation:sw-toast-in var(--duration-base) var(--ease-out);}
@keyframes sw-toast-in{from{opacity:0;transform:translateY(8px) scale(0.98);}to{opacity:1;transform:none;}}
@media (prefers-reduced-motion:reduce){.sw-toast{animation:none;}}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-toast-css")) {
  const s = document.createElement("style");
  s.id = "sworn-toast-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN Toast — a transient notification with a tone accent bar. Render one
 * directly, or stack several inside <Toaster>. Pair with your own timeout logic.
 */
function Toast({
  tone = "info",
  title,
  children,
  onClose,
  className = "",
  ...rest
}) {
  return /*#__PURE__*/React.createElement("div", _extends({
    className: ["sw-toast", `sw-toast--${tone}`, className].filter(Boolean).join(" "),
    role: "status"
  }, rest), /*#__PURE__*/React.createElement("span", {
    className: "sw-toast__accent",
    "aria-hidden": "true"
  }), /*#__PURE__*/React.createElement("div", {
    className: "sw-toast__body"
  }, title && /*#__PURE__*/React.createElement("span", {
    className: "sw-toast__title"
  }, title), children && /*#__PURE__*/React.createElement("span", {
    className: "sw-toast__msg"
  }, children)), onClose && /*#__PURE__*/React.createElement("button", {
    type: "button",
    className: "sw-toast__close",
    "aria-label": "Dismiss",
    onClick: onClose
  }, /*#__PURE__*/React.createElement("svg", {
    viewBox: "0 0 16 16",
    width: "14",
    height: "14",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: "1.75",
    strokeLinecap: "round"
  }, /*#__PURE__*/React.createElement("path", {
    d: "M3,3 L13,13 M13,3 L3,13"
  }))));
}

/** Fixed bottom-right stack container for toasts. */
function Toaster({
  children
}) {
  return /*#__PURE__*/React.createElement("div", {
    className: "sw-toaster",
    "aria-live": "polite"
  }, children);
}
Object.assign(__ds_scope, { Toast, Toaster });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/feedback/Toast.jsx", error: String((e && e.message) || e) }); }

// components/forms/Checkbox.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-check{display:inline-flex;align-items:flex-start;gap:var(--space-3);cursor:pointer;font-family:var(--font-sans);}
.sw-check[data-disabled="true"]{cursor:not-allowed;opacity:var(--opacity-40);}
.sw-check__box{flex-shrink:0;width:18px;height:18px;margin-top:1px;border-radius:var(--radius-xs);
  border:var(--border-medium) solid var(--border-strong);background:var(--surface-card);
  display:flex;align-items:center;justify-content:center;color:var(--paper);
  transition:background var(--duration-fast) var(--ease-standard),border-color var(--duration-fast) var(--ease-standard);}
.sw-check:hover .sw-check__box{border-color:var(--ink-500);}
.sw-check__input{position:absolute;opacity:0;width:0;height:0;}
.sw-check__input:checked + .sw-check__box{background:var(--action-primary);border-color:var(--action-primary);}
.sw-check__input:indeterminate + .sw-check__box{background:var(--action-primary);border-color:var(--action-primary);}
.sw-check__input:focus-visible + .sw-check__box{box-shadow:0 0 0 2px var(--focus-ring-offset),0 0 0 4px var(--focus-ring);}
.sw-check__check{width:11px;height:11px;stroke:currentColor;stroke-width:3;fill:none;
  stroke-linecap:round;stroke-linejoin:round;opacity:0;transition:opacity var(--duration-fast);}
.sw-check__input:checked + .sw-check__box .sw-check__check{opacity:1;}
.sw-check__input:indeterminate + .sw-check__box .sw-check__dash{opacity:1;}
.sw-check__dash{width:10px;height:2px;background:currentColor;border-radius:1px;opacity:0;}
.sw-check__body{display:flex;flex-direction:column;gap:2px;}
.sw-check__label{font-size:var(--text-sm);color:var(--text-primary);line-height:1.4;}
.sw-check__hint{font-size:var(--text-caption);color:var(--text-muted);}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-checkbox-css")) {
  const s = document.createElement("style");
  s.id = "sworn-checkbox-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN Checkbox — dark-ink check with label, hint, and indeterminate support.
 */
function Checkbox({
  label,
  hint,
  checked,
  indeterminate = false,
  disabled = false,
  id,
  className = "",
  ...rest
}) {
  const ref = React.useRef(null);
  React.useEffect(() => {
    if (ref.current) ref.current.indeterminate = indeterminate;
  }, [indeterminate]);
  const fieldId = id || (label ? `cb-${String(label).replace(/\s+/g, "-").toLowerCase()}` : undefined);
  return /*#__PURE__*/React.createElement("label", {
    className: ["sw-check", className].filter(Boolean).join(" "),
    "data-disabled": disabled,
    htmlFor: fieldId
  }, /*#__PURE__*/React.createElement("input", _extends({
    ref: ref,
    id: fieldId,
    type: "checkbox",
    className: "sw-check__input",
    checked: checked,
    disabled: disabled
  }, rest)), /*#__PURE__*/React.createElement("span", {
    className: "sw-check__box",
    "aria-hidden": "true"
  }, /*#__PURE__*/React.createElement("svg", {
    className: "sw-check__check",
    viewBox: "0 0 12 12"
  }, /*#__PURE__*/React.createElement("polyline", {
    points: "1.5,6.5 4.5,9.5 10.5,2.5"
  })), /*#__PURE__*/React.createElement("span", {
    className: "sw-check__dash"
  })), (label || hint) && /*#__PURE__*/React.createElement("span", {
    className: "sw-check__body"
  }, label && /*#__PURE__*/React.createElement("span", {
    className: "sw-check__label"
  }, label), hint && /*#__PURE__*/React.createElement("span", {
    className: "sw-check__hint"
  }, hint)));
}
Object.assign(__ds_scope, { Checkbox });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/forms/Checkbox.jsx", error: String((e && e.message) || e) }); }

// components/forms/Input.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-field{display:flex;flex-direction:column;gap:var(--space-2);font-family:var(--font-sans);}
.sw-field__label{font-size:var(--text-sm);font-weight:var(--weight-medium);color:var(--text-primary);}
.sw-field__req{color:var(--status-error);margin-left:2px;}
.sw-field__hint{font-size:var(--text-caption);color:var(--text-muted);}
.sw-field__error{font-size:var(--text-caption);color:var(--status-error-fg);}
.sw-input{font-family:var(--font-sans);font-size:var(--text-body);color:var(--text-primary);
  background:var(--surface-card);border:var(--border-thin) solid var(--border-default);
  border-radius:var(--radius-sm);padding:9px 12px;min-height:40px;width:100%;
  transition:border-color var(--duration-fast) var(--ease-standard),box-shadow var(--duration-fast) var(--ease-standard);}
.sw-input::placeholder{color:var(--text-faint);}
.sw-input:hover:not(:disabled):not(:focus){border-color:var(--border-strong);}
.sw-input:focus{outline:none;border-color:var(--slate-500);box-shadow:0 0 0 3px var(--slate-100);}
.sw-input:disabled{background:var(--disabled-bg);color:var(--disabled-text);cursor:not-allowed;}
.sw-input--mono{font-family:var(--font-mono);letter-spacing:var(--tracking-mono);font-size:var(--text-sm);}
.sw-input--invalid{border-color:var(--status-error);}
.sw-input--invalid:focus{box-shadow:0 0 0 3px var(--brick-100);border-color:var(--status-error);}
.sw-input--sm{min-height:32px;padding:5px 10px;font-size:var(--text-sm);}
.sw-inputwrap{position:relative;display:flex;align-items:center;}
.sw-inputwrap .sw-input{padding-left:var(--_pl,12px);padding-right:var(--_pr,12px);}
.sw-inputwrap__icon{position:absolute;display:flex;color:var(--text-muted);pointer-events:none;}
.sw-inputwrap__icon--l{left:12px;}
.sw-inputwrap__icon--r{right:12px;}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-input-css")) {
  const s = document.createElement("style");
  s.id = "sworn-input-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN Input — single-line text field with label, hint, error, icon slots,
 * and a `mono` mode for entering hashes / addresses / protocol values.
 */
function Input({
  label,
  hint,
  error,
  required = false,
  mono = false,
  size = "md",
  leadingIcon = null,
  trailingIcon = null,
  id,
  className = "",
  ...rest
}) {
  const fieldId = id || (label ? `in-${label.replace(/\s+/g, "-").toLowerCase()}` : undefined);
  const inputCls = ["sw-input", mono ? "sw-input--mono" : "", error ? "sw-input--invalid" : "", size === "sm" ? "sw-input--sm" : "", className].filter(Boolean).join(" ");
  const input = /*#__PURE__*/React.createElement("input", _extends({
    id: fieldId,
    className: inputCls,
    "aria-invalid": error ? true : undefined,
    "aria-describedby": hint || error ? `${fieldId}-desc` : undefined,
    style: {
      "--_pl": leadingIcon ? "38px" : undefined,
      "--_pr": trailingIcon ? "38px" : undefined
    }
  }, rest));
  return /*#__PURE__*/React.createElement("div", {
    className: "sw-field"
  }, label && /*#__PURE__*/React.createElement("label", {
    className: "sw-field__label",
    htmlFor: fieldId
  }, label, required && /*#__PURE__*/React.createElement("span", {
    className: "sw-field__req",
    "aria-hidden": "true"
  }, "*")), leadingIcon || trailingIcon ? /*#__PURE__*/React.createElement("div", {
    className: "sw-inputwrap"
  }, leadingIcon && /*#__PURE__*/React.createElement("span", {
    className: "sw-inputwrap__icon sw-inputwrap__icon--l"
  }, leadingIcon), input, trailingIcon && /*#__PURE__*/React.createElement("span", {
    className: "sw-inputwrap__icon sw-inputwrap__icon--r"
  }, trailingIcon)) : input, error ? /*#__PURE__*/React.createElement("span", {
    className: "sw-field__error",
    id: `${fieldId}-desc`
  }, error) : hint ? /*#__PURE__*/React.createElement("span", {
    className: "sw-field__hint",
    id: `${fieldId}-desc`
  }, hint) : null);
}
Object.assign(__ds_scope, { Input });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/forms/Input.jsx", error: String((e && e.message) || e) }); }

// components/forms/Radio.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-radiogroup{display:flex;flex-direction:column;gap:var(--space-3);font-family:var(--font-sans);}
.sw-radiogroup--row{flex-direction:row;gap:var(--space-5);flex-wrap:wrap;}
.sw-radio{display:inline-flex;align-items:flex-start;gap:var(--space-3);cursor:pointer;}
.sw-radio[data-disabled="true"]{cursor:not-allowed;opacity:var(--opacity-40);}
.sw-radio__input{position:absolute;opacity:0;width:0;height:0;}
.sw-radio__dot{flex-shrink:0;width:18px;height:18px;margin-top:1px;border-radius:var(--radius-full);
  border:var(--border-medium) solid var(--border-strong);background:var(--surface-card);
  display:flex;align-items:center;justify-content:center;
  transition:border-color var(--duration-fast) var(--ease-standard);}
.sw-radio:hover .sw-radio__dot{border-color:var(--ink-500);}
.sw-radio__dot::after{content:"";width:8px;height:8px;border-radius:var(--radius-full);
  background:var(--action-primary);transform:scale(0);transition:transform var(--duration-fast) var(--ease-out);}
.sw-radio__input:checked + .sw-radio__dot{border-color:var(--action-primary);}
.sw-radio__input:checked + .sw-radio__dot::after{transform:scale(1);}
.sw-radio__input:focus-visible + .sw-radio__dot{box-shadow:0 0 0 2px var(--focus-ring-offset),0 0 0 4px var(--focus-ring);}
.sw-radio__body{display:flex;flex-direction:column;gap:2px;}
.sw-radio__label{font-size:var(--text-sm);color:var(--text-primary);line-height:1.4;}
.sw-radio__hint{font-size:var(--text-caption);color:var(--text-muted);}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-radio-css")) {
  const s = document.createElement("style");
  s.id = "sworn-radio-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/** A single radio option. Usually rendered by RadioGroup. */
function Radio({
  label,
  hint,
  disabled = false,
  className = "",
  ...rest
}) {
  return /*#__PURE__*/React.createElement("label", {
    className: ["sw-radio", className].filter(Boolean).join(" "),
    "data-disabled": disabled
  }, /*#__PURE__*/React.createElement("input", _extends({
    type: "radio",
    className: "sw-radio__input",
    disabled: disabled
  }, rest)), /*#__PURE__*/React.createElement("span", {
    className: "sw-radio__dot",
    "aria-hidden": "true"
  }), (label || hint) && /*#__PURE__*/React.createElement("span", {
    className: "sw-radio__body"
  }, label && /*#__PURE__*/React.createElement("span", {
    className: "sw-radio__label"
  }, label), hint && /*#__PURE__*/React.createElement("span", {
    className: "sw-radio__hint"
  }, hint)));
}

/**
 * SWORN RadioGroup — grouped single-choice control. Pass `options`
 * (strings or {value,label,hint}) plus `name`, `value`, and `onChange`.
 */
function RadioGroup({
  name,
  value,
  onChange,
  options = [],
  row = false,
  className = ""
}) {
  return /*#__PURE__*/React.createElement("div", {
    className: ["sw-radiogroup", row ? "sw-radiogroup--row" : "", className].filter(Boolean).join(" "),
    role: "radiogroup"
  }, options.map(o => {
    const val = typeof o === "string" ? o : o.value;
    const lab = typeof o === "string" ? o : o.label;
    const hint = typeof o === "string" ? undefined : o.hint;
    return /*#__PURE__*/React.createElement(Radio, {
      key: val,
      name: name,
      value: val,
      label: lab,
      hint: hint,
      checked: value === val,
      onChange: onChange
    });
  }));
}
Object.assign(__ds_scope, { Radio, RadioGroup });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/forms/Radio.jsx", error: String((e && e.message) || e) }); }

// components/forms/Select.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-selectwrap{position:relative;display:flex;align-items:center;}
.sw-select{appearance:none;-webkit-appearance:none;font-family:var(--font-sans);
  font-size:var(--text-body);color:var(--text-primary);background:var(--surface-card);
  border:var(--border-thin) solid var(--border-default);border-radius:var(--radius-sm);
  padding:9px 36px 9px 12px;min-height:40px;width:100%;cursor:pointer;
  transition:border-color var(--duration-fast) var(--ease-standard),box-shadow var(--duration-fast) var(--ease-standard);}
.sw-select:hover:not(:disabled):not(:focus){border-color:var(--border-strong);}
.sw-select:focus{outline:none;border-color:var(--slate-500);box-shadow:0 0 0 3px var(--slate-100);}
.sw-select:disabled{background:var(--disabled-bg);color:var(--disabled-text);cursor:not-allowed;}
.sw-selectwrap__chev{position:absolute;right:12px;pointer-events:none;color:var(--text-muted);
  width:0;height:0;border-left:5px solid transparent;border-right:5px solid transparent;
  border-top:5px solid currentColor;}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-select-css")) {
  const s = document.createElement("style");
  s.id = "sworn-select-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN Select — native dropdown with SWORN chrome. Pass `options` as
 * strings or {value,label} objects, or provide <option> children directly.
 */
function Select({
  label,
  hint,
  error,
  required = false,
  options = [],
  placeholder,
  id,
  className = "",
  children,
  ...rest
}) {
  const fieldId = id || (label ? `sel-${label.replace(/\s+/g, "-").toLowerCase()}` : undefined);
  return /*#__PURE__*/React.createElement("div", {
    className: "sw-field"
  }, label && /*#__PURE__*/React.createElement("label", {
    className: "sw-field__label",
    htmlFor: fieldId
  }, label, required && /*#__PURE__*/React.createElement("span", {
    className: "sw-field__req",
    "aria-hidden": "true"
  }, "*")), /*#__PURE__*/React.createElement("div", {
    className: "sw-selectwrap"
  }, /*#__PURE__*/React.createElement("select", _extends({
    id: fieldId,
    className: ["sw-select", className].filter(Boolean).join(" "),
    "aria-invalid": error ? true : undefined
  }, rest), placeholder && /*#__PURE__*/React.createElement("option", {
    value: "",
    disabled: true
  }, placeholder), children, options.map(o => {
    const val = typeof o === "string" ? o : o.value;
    const lab = typeof o === "string" ? o : o.label;
    return /*#__PURE__*/React.createElement("option", {
      key: val,
      value: val
    }, lab);
  })), /*#__PURE__*/React.createElement("span", {
    className: "sw-selectwrap__chev",
    "aria-hidden": "true"
  })), error ? /*#__PURE__*/React.createElement("span", {
    className: "sw-field__error"
  }, error) : hint ? /*#__PURE__*/React.createElement("span", {
    className: "sw-field__hint"
  }, hint) : null);
}
Object.assign(__ds_scope, { Select });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/forms/Select.jsx", error: String((e && e.message) || e) }); }

// components/forms/Slider.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-slider{display:flex;flex-direction:column;gap:var(--space-2);font-family:var(--font-sans);width:100%;}
.sw-slider__top{display:flex;justify-content:space-between;align-items:baseline;}
.sw-slider__label{font-size:var(--text-sm);font-weight:var(--weight-medium);color:var(--text-primary);}
.sw-slider__val{font-family:var(--font-mono);font-size:var(--text-sm);color:var(--text-secondary);font-variant-numeric:tabular-nums;}
.sw-slider__input{-webkit-appearance:none;appearance:none;width:100%;height:4px;border-radius:var(--radius-full);
  background:var(--ink-200);outline:none;cursor:pointer;}
.sw-slider__input::-webkit-slider-thumb{-webkit-appearance:none;appearance:none;width:18px;height:18px;
  border-radius:var(--radius-full);background:var(--action-primary);border:2px solid var(--paper);
  box-shadow:var(--shadow-sm);cursor:pointer;transition:transform var(--duration-fast) var(--ease-standard);}
.sw-slider__input::-moz-range-thumb{width:16px;height:16px;border-radius:var(--radius-full);
  background:var(--action-primary);border:2px solid var(--paper);box-shadow:var(--shadow-sm);cursor:pointer;}
.sw-slider__input:hover::-webkit-slider-thumb{transform:scale(1.08);}
.sw-slider__input:focus-visible::-webkit-slider-thumb{box-shadow:0 0 0 4px var(--slate-100);}
.sw-slider__input:disabled{opacity:var(--opacity-40);cursor:not-allowed;}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-slider-css")) {
  const s = document.createElement("style");
  s.id = "sworn-slider-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN Slider — range input with label and live value readout.
 * The filled track reflects the current value against min/max.
 */
function Slider({
  label,
  value,
  min = 0,
  max = 100,
  step = 1,
  format,
  id,
  className = "",
  ...rest
}) {
  const fieldId = id || (label ? `sl-${String(label).replace(/\s+/g, "-").toLowerCase()}` : undefined);
  const pct = (Number(value) - min) / (max - min) * 100;
  const display = format ? format(value) : value;
  return /*#__PURE__*/React.createElement("div", {
    className: ["sw-slider", className].filter(Boolean).join(" ")
  }, (label || value !== undefined) && /*#__PURE__*/React.createElement("div", {
    className: "sw-slider__top"
  }, label && /*#__PURE__*/React.createElement("label", {
    className: "sw-slider__label",
    htmlFor: fieldId
  }, label), value !== undefined && /*#__PURE__*/React.createElement("span", {
    className: "sw-slider__val"
  }, display)), /*#__PURE__*/React.createElement("input", _extends({
    id: fieldId,
    type: "range",
    className: "sw-slider__input",
    min: min,
    max: max,
    step: step,
    value: value,
    style: {
      background: `linear-gradient(to right, var(--action-primary) 0%, var(--action-primary) ${pct}%, var(--ink-200) ${pct}%, var(--ink-200) 100%)`
    }
  }, rest)));
}
Object.assign(__ds_scope, { Slider });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/forms/Slider.jsx", error: String((e && e.message) || e) }); }

// components/forms/Switch.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-switch{display:inline-flex;align-items:center;gap:var(--space-3);cursor:pointer;font-family:var(--font-sans);}
.sw-switch[data-disabled="true"]{cursor:not-allowed;opacity:var(--opacity-40);}
.sw-switch__input{position:absolute;opacity:0;width:0;height:0;}
.sw-switch__track{position:relative;flex-shrink:0;width:38px;height:22px;border-radius:var(--radius-full);
  background:var(--ink-300);transition:background var(--duration-base) var(--ease-standard);}
.sw-switch__thumb{position:absolute;top:2px;left:2px;width:18px;height:18px;border-radius:var(--radius-full);
  background:var(--paper);box-shadow:var(--shadow-sm);transition:transform var(--duration-base) var(--ease-out);}
.sw-switch__input:checked + .sw-switch__track{background:var(--action-primary);}
.sw-switch__input:checked + .sw-switch__track .sw-switch__thumb{transform:translateX(16px);}
.sw-switch__input:focus-visible + .sw-switch__track{box-shadow:0 0 0 2px var(--focus-ring-offset),0 0 0 4px var(--focus-ring);}
.sw-switch__label{font-size:var(--text-sm);color:var(--text-primary);}
.sw-switch--sm .sw-switch__track{width:32px;height:18px;}
.sw-switch--sm .sw-switch__thumb{width:14px;height:14px;}
.sw-switch--sm .sw-switch__input:checked + .sw-switch__track .sw-switch__thumb{transform:translateX(14px);}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-switch-css")) {
  const s = document.createElement("style");
  s.id = "sworn-switch-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN Switch — a binary toggle for instantly-applied settings.
 * Use for on/off state; use Checkbox for form selection.
 */
function Switch({
  label,
  checked,
  disabled = false,
  size = "md",
  id,
  className = "",
  ...rest
}) {
  const fieldId = id || (label ? `sw-${String(label).replace(/\s+/g, "-").toLowerCase()}` : undefined);
  return /*#__PURE__*/React.createElement("label", {
    className: ["sw-switch", size === "sm" ? "sw-switch--sm" : "", className].filter(Boolean).join(" "),
    "data-disabled": disabled,
    htmlFor: fieldId
  }, /*#__PURE__*/React.createElement("input", _extends({
    id: fieldId,
    type: "checkbox",
    role: "switch",
    className: "sw-switch__input",
    checked: checked,
    disabled: disabled
  }, rest)), /*#__PURE__*/React.createElement("span", {
    className: "sw-switch__track",
    "aria-hidden": "true"
  }, /*#__PURE__*/React.createElement("span", {
    className: "sw-switch__thumb"
  })), label && /*#__PURE__*/React.createElement("span", {
    className: "sw-switch__label"
  }, label));
}
Object.assign(__ds_scope, { Switch });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/forms/Switch.jsx", error: String((e && e.message) || e) }); }

// components/forms/Textarea.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-textarea{font-family:var(--font-sans);font-size:var(--text-body);color:var(--text-primary);
  background:var(--surface-card);border:var(--border-thin) solid var(--border-default);
  border-radius:var(--radius-sm);padding:10px 12px;width:100%;min-height:96px;resize:vertical;
  line-height:var(--leading-normal);
  transition:border-color var(--duration-fast) var(--ease-standard),box-shadow var(--duration-fast) var(--ease-standard);}
.sw-textarea::placeholder{color:var(--text-faint);}
.sw-textarea:hover:not(:disabled):not(:focus){border-color:var(--border-strong);}
.sw-textarea:focus{outline:none;border-color:var(--slate-500);box-shadow:0 0 0 3px var(--slate-100);}
.sw-textarea:disabled{background:var(--disabled-bg);color:var(--disabled-text);cursor:not-allowed;}
.sw-textarea--mono{font-family:var(--font-mono);font-size:var(--text-sm);letter-spacing:var(--tracking-mono);}
.sw-textarea--invalid{border-color:var(--status-error);}
.sw-textarea__foot{display:flex;justify-content:flex-end;font-size:var(--text-caption);color:var(--text-faint);font-variant-numeric:tabular-nums;}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-textarea-css")) {
  const s = document.createElement("style");
  s.id = "sworn-textarea-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN Textarea — multi-line input with optional character counter and mono mode
 * (for evidence text, statements, or code).
 */
function Textarea({
  label,
  hint,
  error,
  required = false,
  mono = false,
  maxLength,
  showCount = false,
  value,
  id,
  className = "",
  ...rest
}) {
  const fieldId = id || (label ? `ta-${label.replace(/\s+/g, "-").toLowerCase()}` : undefined);
  const cls = ["sw-textarea", mono ? "sw-textarea--mono" : "", error ? "sw-textarea--invalid" : "", className].filter(Boolean).join(" ");
  const count = typeof value === "string" ? value.length : 0;
  return /*#__PURE__*/React.createElement("div", {
    className: "sw-field"
  }, label && /*#__PURE__*/React.createElement("label", {
    className: "sw-field__label",
    htmlFor: fieldId
  }, label, required && /*#__PURE__*/React.createElement("span", {
    className: "sw-field__req",
    "aria-hidden": "true"
  }, "*")), /*#__PURE__*/React.createElement("textarea", _extends({
    id: fieldId,
    className: cls,
    maxLength: maxLength,
    value: value,
    "aria-invalid": error ? true : undefined
  }, rest)), showCount && maxLength && /*#__PURE__*/React.createElement("div", {
    className: "sw-textarea__foot"
  }, count, " / ", maxLength), error ? /*#__PURE__*/React.createElement("span", {
    className: "sw-field__error"
  }, error) : hint ? /*#__PURE__*/React.createElement("span", {
    className: "sw-field__hint"
  }, hint) : null);
}
Object.assign(__ds_scope, { Textarea });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/forms/Textarea.jsx", error: String((e && e.message) || e) }); }

// components/navigation/Breadcrumbs.jsx
try { (() => {
const CSS = `
.sw-crumbs{display:flex;align-items:center;flex-wrap:wrap;gap:6px;font-family:var(--font-sans);
  font-size:var(--text-sm);}
.sw-crumbs__item{color:var(--text-muted);text-decoration:none;display:inline-flex;align-items:center;gap:6px;
  transition:color var(--duration-fast) var(--ease-standard);}
.sw-crumbs__item:hover{color:var(--text-secondary);}
.sw-crumbs__item[aria-current="page"]{color:var(--text-primary);font-weight:var(--weight-medium);}
.sw-crumbs__sep{color:var(--text-faint);display:inline-flex;user-select:none;}
.sw-crumbs__sep svg{width:14px;height:14px;stroke:currentColor;stroke-width:1.75;fill:none;stroke-linecap:round;stroke-linejoin:round;}
.sw-crumbs__item--mono{font-family:var(--font-mono);font-size:var(--text-caption);letter-spacing:var(--tracking-mono);}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-crumbs-css")) {
  const s = document.createElement("style");
  s.id = "sworn-crumbs-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN Breadcrumbs — hierarchical path with chevron separators. Pass `items`
 * ({label,href,mono}); the last is marked as the current page.
 */
function Breadcrumbs({
  items = [],
  className = ""
}) {
  return /*#__PURE__*/React.createElement("nav", {
    className: ["sw-crumbs", className].filter(Boolean).join(" "),
    "aria-label": "Breadcrumb"
  }, items.map((it, i) => {
    const last = i === items.length - 1;
    const cls = ["sw-crumbs__item", it.mono ? "sw-crumbs__item--mono" : ""].filter(Boolean).join(" ");
    return /*#__PURE__*/React.createElement(React.Fragment, {
      key: i
    }, last ? /*#__PURE__*/React.createElement("span", {
      className: cls,
      "aria-current": "page"
    }, it.label) : /*#__PURE__*/React.createElement("a", {
      className: cls,
      href: it.href || "#"
    }, it.label), !last && /*#__PURE__*/React.createElement("span", {
      className: "sw-crumbs__sep",
      "aria-hidden": "true"
    }, /*#__PURE__*/React.createElement("svg", {
      viewBox: "0 0 16 16"
    }, /*#__PURE__*/React.createElement("polyline", {
      points: "6,3 11,8 6,13"
    }))));
  }));
}
Object.assign(__ds_scope, { Breadcrumbs });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/navigation/Breadcrumbs.jsx", error: String((e && e.message) || e) }); }

// components/navigation/Navbar.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-navbar{position:sticky;top:0;z-index:var(--z-sticky);display:flex;align-items:center;gap:var(--space-5);
  height:60px;padding:0 var(--space-6);font-family:var(--font-sans);
  background:color-mix(in srgb, var(--surface-base) 82%, transparent);
  backdrop-filter:var(--backdrop);-webkit-backdrop-filter:var(--backdrop);
  border-bottom:var(--border-thin) solid var(--border-subtle);}
.sw-navbar__brand{display:inline-flex;align-items:center;gap:10px;text-decoration:none;color:var(--text-primary);}
.sw-navbar__mark{font-family:var(--font-sans);font-weight:var(--weight-semibold);letter-spacing:0.16em;font-size:16px;}
.sw-navbar__nav{display:flex;align-items:center;gap:2px;margin-left:var(--space-4);}
.sw-navbar__link{font-size:var(--text-sm);font-weight:var(--weight-medium);color:var(--text-muted);
  text-decoration:none;padding:7px 11px;border-radius:var(--radius-sm);
  transition:color var(--duration-fast),background var(--duration-fast);}
.sw-navbar__link:hover{color:var(--text-primary);background:var(--surface-hover);}
.sw-navbar__link[data-active="true"]{color:var(--text-primary);}
.sw-navbar__spacer{flex:1;}
.sw-navbar__actions{display:flex;align-items:center;gap:var(--space-3);}
@media (max-width:768px){.sw-navbar__nav{display:none;}}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-navbar-css")) {
  const s = document.createElement("style");
  s.id = "sworn-navbar-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN Navbar — sticky top navigation with a blurred warm backdrop, wordmark,
 * inline links, and an actions slot. Pass `links` ({label,href,active}).
 */
function Navbar({
  brand = "SWORN",
  links = [],
  actions,
  className = "",
  ...rest
}) {
  return /*#__PURE__*/React.createElement("header", _extends({
    className: ["sw-navbar", className].filter(Boolean).join(" ")
  }, rest), /*#__PURE__*/React.createElement("a", {
    className: "sw-navbar__brand",
    href: "#"
  }, /*#__PURE__*/React.createElement("span", {
    className: "sw-navbar__mark"
  }, brand)), /*#__PURE__*/React.createElement("nav", {
    className: "sw-navbar__nav"
  }, links.map((l, i) => /*#__PURE__*/React.createElement("a", {
    key: i,
    className: "sw-navbar__link",
    href: l.href || "#",
    "data-active": !!l.active
  }, l.label))), /*#__PURE__*/React.createElement("span", {
    className: "sw-navbar__spacer"
  }), actions && /*#__PURE__*/React.createElement("div", {
    className: "sw-navbar__actions"
  }, actions));
}
Object.assign(__ds_scope, { Navbar });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/navigation/Navbar.jsx", error: String((e && e.message) || e) }); }

// components/navigation/Sidebar.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-sidebar{display:flex;flex-direction:column;width:236px;flex-shrink:0;height:100%;
  background:var(--surface-card);border-right:var(--border-thin) solid var(--border-subtle);
  font-family:var(--font-sans);padding:var(--space-4) var(--space-3);gap:var(--space-1);}
.sw-sidebar__section{font-size:var(--text-label);font-weight:var(--weight-semibold);letter-spacing:var(--tracking-label);
  text-transform:uppercase;color:var(--text-faint);padding:12px 10px 6px;}
.sw-sidebar__item{display:flex;align-items:center;gap:10px;padding:8px 10px;border-radius:var(--radius-sm);
  font-size:var(--text-sm);font-weight:var(--weight-medium);color:var(--text-secondary);text-decoration:none;
  cursor:pointer;transition:color var(--duration-fast),background var(--duration-fast);position:relative;}
.sw-sidebar__item:hover{background:var(--surface-hover);color:var(--text-primary);}
.sw-sidebar__item[data-active="true"]{background:var(--surface-active);color:var(--text-primary);}
.sw-sidebar__item[data-active="true"]::before{content:"";position:absolute;left:-3px;top:8px;bottom:8px;width:3px;
  border-radius:var(--radius-full);background:var(--action-accent);}
.sw-sidebar__icon{display:flex;flex-shrink:0;color:currentColor;}
.sw-sidebar__icon svg,.sw-sidebar__icon i{width:18px;height:18px;}
.sw-sidebar__label{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}
.sw-sidebar__badge{font-family:var(--font-mono);font-size:var(--text-micro);color:var(--text-muted);
  background:var(--surface-sunken);padding:1px 6px;border-radius:var(--radius-full);}
.sw-sidebar__spacer{flex:1;}
.sw-sidebar__foot{padding-top:var(--space-3);border-top:var(--border-thin) solid var(--divider);margin-top:var(--space-2);}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-sidebar-css")) {
  const s = document.createElement("style");
  s.id = "sworn-sidebar-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN Sidebar — vertical app navigation. Pass `sections`
 * ({title, items:[{label,icon,badge,active,onClick}]}). Active item gets a
 * clay accent rail. `footer` renders pinned at the bottom.
 */
function Sidebar({
  sections = [],
  footer,
  className = "",
  ...rest
}) {
  return /*#__PURE__*/React.createElement("aside", _extends({
    className: ["sw-sidebar", className].filter(Boolean).join(" ")
  }, rest), sections.map((sec, si) => /*#__PURE__*/React.createElement(React.Fragment, {
    key: si
  }, sec.title && /*#__PURE__*/React.createElement("div", {
    className: "sw-sidebar__section"
  }, sec.title), sec.items.map((it, ii) => /*#__PURE__*/React.createElement("a", {
    key: ii,
    className: "sw-sidebar__item",
    href: it.href || "#",
    "data-active": !!it.active,
    onClick: it.onClick
  }, it.icon && /*#__PURE__*/React.createElement("span", {
    className: "sw-sidebar__icon"
  }, it.icon), /*#__PURE__*/React.createElement("span", {
    className: "sw-sidebar__label"
  }, it.label), it.badge != null && /*#__PURE__*/React.createElement("span", {
    className: "sw-sidebar__badge"
  }, it.badge))))), footer && /*#__PURE__*/React.createElement(React.Fragment, null, /*#__PURE__*/React.createElement("span", {
    className: "sw-sidebar__spacer"
  }), /*#__PURE__*/React.createElement("div", {
    className: "sw-sidebar__foot"
  }, footer)));
}
Object.assign(__ds_scope, { Sidebar });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/navigation/Sidebar.jsx", error: String((e && e.message) || e) }); }

// components/navigation/Tabs.jsx
try { (() => {
const CSS = `
.sw-tabs{font-family:var(--font-sans);}
.sw-tablist{display:flex;gap:2px;border-bottom:var(--border-thin) solid var(--border-default);position:relative;}
.sw-tablist--pill{gap:4px;border-bottom:none;background:var(--surface-sunken);padding:3px;border-radius:var(--radius-md);
  width:fit-content;}
.sw-tab{position:relative;display:inline-flex;align-items:center;gap:7px;font-family:inherit;
  font-size:var(--text-sm);font-weight:var(--weight-medium);color:var(--text-muted);background:transparent;
  border:none;cursor:pointer;padding:10px 14px;transition:color var(--duration-fast) var(--ease-standard);}
.sw-tab:hover{color:var(--text-secondary);}
.sw-tab[data-active="true"]{color:var(--text-primary);}
.sw-tab__underline{position:absolute;left:10px;right:10px;bottom:-1px;height:2px;border-radius:2px 2px 0 0;
  background:var(--action-primary);}
.sw-tablist--pill .sw-tab{border-radius:var(--radius-sm);padding:6px 14px;}
.sw-tablist--pill .sw-tab[data-active="true"]{background:var(--surface-raised);color:var(--text-primary);box-shadow:var(--shadow-xs);}
.sw-tab__count{font-family:var(--font-mono);font-size:var(--text-micro);color:var(--text-faint);
  background:var(--surface-active);padding:1px 6px;border-radius:var(--radius-full);}
.sw-tab[data-active="true"] .sw-tab__count{color:var(--text-secondary);}
.sw-tab:focus-visible{outline:none;box-shadow:0 0 0 2px var(--focus-ring-offset),0 0 0 4px var(--focus-ring);border-radius:var(--radius-sm);}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-tabs-css")) {
  const s = document.createElement("style");
  s.id = "sworn-tabs-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN Tabs — underlined (default) or pill segmented navigation. Controlled
 * via `value`/`onChange`; pass `items` ({value,label,count,icon}).
 */
function Tabs({
  items = [],
  value,
  onChange,
  variant = "underline",
  className = ""
}) {
  return /*#__PURE__*/React.createElement("div", {
    className: ["sw-tabs", className].filter(Boolean).join(" ")
  }, /*#__PURE__*/React.createElement("div", {
    className: ["sw-tablist", variant === "pill" ? "sw-tablist--pill" : ""].filter(Boolean).join(" "),
    role: "tablist"
  }, items.map(it => {
    const active = value === it.value;
    return /*#__PURE__*/React.createElement("button", {
      key: it.value,
      type: "button",
      role: "tab",
      "aria-selected": active,
      "data-active": active,
      className: "sw-tab",
      onClick: () => onChange && onChange(it.value)
    }, it.icon, /*#__PURE__*/React.createElement("span", null, it.label), it.count != null && /*#__PURE__*/React.createElement("span", {
      className: "sw-tab__count"
    }, it.count), active && variant !== "pill" && /*#__PURE__*/React.createElement("span", {
      className: "sw-tab__underline"
    }));
  })));
}
Object.assign(__ds_scope, { Tabs });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/navigation/Tabs.jsx", error: String((e && e.message) || e) }); }

// components/protocol/BondStatus.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-bond{display:flex;flex-direction:column;gap:10px;font-family:var(--font-sans);
  border:var(--border-thin) solid var(--border-default);border-radius:var(--radius-md);
  padding:14px 16px;background:var(--surface-card);}
.sw-bond__top{display:flex;align-items:center;justify-content:space-between;gap:12px;}
.sw-bond__label{display:flex;align-items:center;gap:8px;font-size:var(--text-label);font-weight:var(--weight-semibold);
  letter-spacing:var(--tracking-label);text-transform:uppercase;color:var(--text-muted);}
.sw-bond__label svg{width:15px;height:15px;stroke:var(--bond);stroke-width:1.75;fill:none;stroke-linecap:round;stroke-linejoin:round;}
.sw-bond__amt{font-family:var(--font-mono);font-size:var(--text-h4);font-weight:var(--weight-medium);
  color:var(--text-primary);font-variant-numeric:tabular-nums;letter-spacing:-0.01em;}
.sw-bond__amt small{font-size:var(--text-sm);color:var(--text-muted);margin-left:4px;font-weight:400;}
.sw-bond__bar{display:flex;height:8px;border-radius:var(--radius-full);overflow:hidden;background:var(--ink-100);}
.sw-bond__seg{height:100%;}
.sw-bond__seg--custody{background:var(--bond);}
.sw-bond__seg--risk{background:var(--brick-400);}
.sw-bond__legend{display:flex;gap:16px;flex-wrap:wrap;}
.sw-bond__leg{display:flex;align-items:center;gap:6px;font-size:var(--text-caption);color:var(--text-secondary);font-variant-numeric:tabular-nums;}
.sw-bond__swatch{width:9px;height:9px;border-radius:2px;flex-shrink:0;}
.sw-bond__leg--custody .sw-bond__swatch{background:var(--bond);}
.sw-bond__leg--risk .sw-bond__swatch{background:var(--brick-400);}
.sw-bond__leg--protocol .sw-bond__swatch{background:var(--ink-400);}
.sw-bond__leg b{font-family:var(--font-mono);font-weight:var(--weight-medium);color:var(--text-primary);}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-bond-css")) {
  const s = document.createElement("style");
  s.id = "sworn-bond-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN BondStatus — a custodied-bond readout showing the total staked, the
 * split between the asserter's stake and the amount at risk, and the protocol
 * fee. Bonds are the economic heart of SWORN; render this on every assertion.
 */
function BondStatus({
  total,
  unit = "GEN",
  atRisk = 0,
  protocolFee,
  className = "",
  ...rest
}) {
  const t = Number(total) || 0;
  const risk = Number(atRisk) || 0;
  const custody = Math.max(0, t - risk);
  const riskPct = t ? risk / t * 100 : 0;
  return /*#__PURE__*/React.createElement("div", _extends({
    className: ["sw-bond", className].filter(Boolean).join(" ")
  }, rest), /*#__PURE__*/React.createElement("div", {
    className: "sw-bond__top"
  }, /*#__PURE__*/React.createElement("span", {
    className: "sw-bond__label"
  }, /*#__PURE__*/React.createElement("svg", {
    viewBox: "0 0 24 24"
  }, /*#__PURE__*/React.createElement("path", {
    d: "M12 3 L20 6.5 V12 C20 16.5 16.5 19.5 12 21 C7.5 19.5 4 16.5 4 12 V6.5 Z"
  }), /*#__PURE__*/React.createElement("polyline", {
    points: "9 12 11.5 14.5 15.5 10"
  })), "Bond custodied"), /*#__PURE__*/React.createElement("span", {
    className: "sw-bond__amt"
  }, total, /*#__PURE__*/React.createElement("small", null, unit))), /*#__PURE__*/React.createElement("div", {
    className: "sw-bond__bar",
    role: "img",
    "aria-label": `${custody} custodied, ${risk} at risk`
  }, /*#__PURE__*/React.createElement("span", {
    className: "sw-bond__seg sw-bond__seg--custody",
    style: {
      width: `${100 - riskPct}%`
    }
  }), /*#__PURE__*/React.createElement("span", {
    className: "sw-bond__seg sw-bond__seg--risk",
    style: {
      width: `${riskPct}%`
    }
  })), /*#__PURE__*/React.createElement("div", {
    className: "sw-bond__legend"
  }, /*#__PURE__*/React.createElement("span", {
    className: "sw-bond__leg sw-bond__leg--custody"
  }, /*#__PURE__*/React.createElement("span", {
    className: "sw-bond__swatch"
  }), "Staked ", /*#__PURE__*/React.createElement("b", null, custody.toFixed(6))), risk > 0 && /*#__PURE__*/React.createElement("span", {
    className: "sw-bond__leg sw-bond__leg--risk"
  }, /*#__PURE__*/React.createElement("span", {
    className: "sw-bond__swatch"
  }), "At risk ", /*#__PURE__*/React.createElement("b", null, risk.toFixed(6))), protocolFee != null && /*#__PURE__*/React.createElement("span", {
    className: "sw-bond__leg sw-bond__leg--protocol"
  }, /*#__PURE__*/React.createElement("span", {
    className: "sw-bond__swatch"
  }), "Protocol fee ", /*#__PURE__*/React.createElement("b", null, protocolFee))));
}
Object.assign(__ds_scope, { BondStatus });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/protocol/BondStatus.jsx", error: String((e && e.message) || e) }); }

// components/protocol/ChallengeWindow.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-cwin{display:flex;flex-direction:column;gap:10px;font-family:var(--font-sans);
  border:var(--border-thin) solid var(--border-default);border-radius:var(--radius-md);
  padding:14px 16px;background:var(--surface-card);}
.sw-cwin--open{border-color:var(--ochre-100);background:var(--ochre-50);}
.sw-cwin--closed{border-color:var(--pine-100);background:var(--pine-50);}
.sw-cwin__top{display:flex;align-items:center;justify-content:space-between;gap:12px;}
.sw-cwin__label{display:flex;align-items:center;gap:8px;font-size:var(--text-label);font-weight:var(--weight-semibold);
  letter-spacing:var(--tracking-label);text-transform:uppercase;color:var(--text-secondary);}
.sw-cwin__label svg{width:15px;height:15px;stroke:currentColor;stroke-width:1.75;fill:none;stroke-linecap:round;stroke-linejoin:round;}
.sw-cwin--open .sw-cwin__label{color:var(--ochre-600);}
.sw-cwin--closed .sw-cwin__label{color:var(--pine-600);}
.sw-cwin__time{font-family:var(--font-mono);font-size:var(--text-h5);font-weight:var(--weight-medium);
  color:var(--text-primary);font-variant-numeric:tabular-nums;letter-spacing:-0.01em;}
.sw-cwin__track{height:6px;border-radius:var(--radius-full);background:color-mix(in srgb,var(--ochre-500) 16%,transparent);overflow:hidden;}
.sw-cwin--closed .sw-cwin__track{background:color-mix(in srgb,var(--pine-500) 16%,transparent);}
.sw-cwin__fill{height:100%;border-radius:var(--radius-full);background:var(--ochre-500);transition:width var(--duration-slow) var(--ease-out);}
.sw-cwin--closed .sw-cwin__fill{background:var(--pine-500);width:100%;}
.sw-cwin__foot{display:flex;justify-content:space-between;font-size:var(--text-caption);color:var(--text-muted);font-variant-numeric:tabular-nums;}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-cwin-css")) {
  const s = document.createElement("style");
  s.id = "sworn-cwin-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN ChallengeWindow — the optimistic challenge countdown. While open, an
 * assertion stands as TRUE for free; if the timer elapses unchallenged it
 * finalizes. Pass `remaining`/`total` (same unit) and a formatted `remainingLabel`.
 */
function ChallengeWindow({
  remaining = 0,
  total = 1,
  remainingLabel,
  closed = false,
  startedLabel,
  endsLabel,
  className = "",
  ...rest
}) {
  const pct = closed ? 100 : Math.max(0, Math.min(100, (total - remaining) / total * 100));
  const state = closed ? "closed" : "open";
  return /*#__PURE__*/React.createElement("div", _extends({
    className: ["sw-cwin", `sw-cwin--${state}`, className].filter(Boolean).join(" ")
  }, rest), /*#__PURE__*/React.createElement("div", {
    className: "sw-cwin__top"
  }, /*#__PURE__*/React.createElement("span", {
    className: "sw-cwin__label"
  }, /*#__PURE__*/React.createElement("svg", {
    viewBox: "0 0 24 24"
  }, /*#__PURE__*/React.createElement("circle", {
    cx: "12",
    cy: "13",
    r: "8"
  }), /*#__PURE__*/React.createElement("polyline", {
    points: "12 9 12 13 15 15"
  }), /*#__PURE__*/React.createElement("line", {
    x1: "9",
    y1: "2.5",
    x2: "15",
    y2: "2.5"
  })), closed ? "Window closed" : "Challenge window open"), /*#__PURE__*/React.createElement("span", {
    className: "sw-cwin__time"
  }, closed ? "Finalized" : remainingLabel || `${remaining}`)), /*#__PURE__*/React.createElement("div", {
    className: "sw-cwin__track",
    role: "progressbar",
    "aria-valuenow": Math.round(pct),
    "aria-valuemin": 0,
    "aria-valuemax": 100
  }, /*#__PURE__*/React.createElement("div", {
    className: "sw-cwin__fill",
    style: {
      width: `${pct}%`
    }
  })), (startedLabel || endsLabel) && /*#__PURE__*/React.createElement("div", {
    className: "sw-cwin__foot"
  }, /*#__PURE__*/React.createElement("span", null, startedLabel), /*#__PURE__*/React.createElement("span", null, endsLabel)));
}
Object.assign(__ds_scope, { ChallengeWindow });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/protocol/ChallengeWindow.jsx", error: String((e && e.message) || e) }); }

// components/protocol/ConsensusTimeline.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-timeline{display:flex;flex-direction:column;font-family:var(--font-sans);}
.sw-tl-step{display:grid;grid-template-columns:28px 1fr;gap:12px;position:relative;}
.sw-tl-rail{display:flex;flex-direction:column;align-items:center;}
.sw-tl-node{width:26px;height:26px;border-radius:var(--radius-full);flex-shrink:0;display:flex;
  align-items:center;justify-content:center;border:var(--border-medium) solid var(--border-strong);
  background:var(--surface-card);color:var(--text-muted);z-index:1;}
.sw-tl-node svg{width:13px;height:13px;stroke:currentColor;stroke-width:2.4;fill:none;stroke-linecap:round;stroke-linejoin:round;}
.sw-tl-node__num{font-family:var(--font-mono);font-size:11px;font-weight:var(--weight-medium);}
.sw-tl-line{width:2px;flex:1;background:var(--border-default);min-height:14px;}
.sw-tl-step:last-child .sw-tl-line{display:none;}
.sw-tl-body{padding-bottom:18px;padding-top:3px;min-width:0;}
.sw-tl-title{font-size:var(--text-sm);font-weight:var(--weight-semibold);color:var(--text-primary);
  display:flex;align-items:center;gap:8px;flex-wrap:wrap;}
.sw-tl-desc{font-size:var(--text-caption);color:var(--text-muted);margin-top:2px;line-height:1.5;}
.sw-tl-time{font-family:var(--font-mono);font-size:var(--text-micro);color:var(--text-faint);margin-left:auto;}
/* done */
.sw-tl-step[data-state="done"] .sw-tl-node{background:var(--action-primary);border-color:var(--action-primary);color:var(--paper);}
.sw-tl-step[data-state="done"] .sw-tl-line{background:var(--action-primary);}
/* current */
.sw-tl-step[data-state="current"] .sw-tl-node{border-color:var(--action-accent);color:var(--action-accent);
  box-shadow:0 0 0 4px color-mix(in srgb,var(--action-accent) 15%,transparent);}
.sw-tl-step[data-state="current"] .sw-tl-title{color:var(--text-primary);}
/* slash accent */
.sw-tl-step[data-tone="slash"][data-state="done"] .sw-tl-node{background:var(--brick-500);border-color:var(--brick-500);}
.sw-tl-step[data-tone="slash"][data-state="done"] .sw-tl-line{background:var(--brick-500);}
/* upcoming inherits default muted */
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-timeline-css")) {
  const s = document.createElement("style");
  s.id = "sworn-timeline-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}
const CHECK = /*#__PURE__*/React.createElement("polyline", {
  points: "3,8 6.5,12 13,4"
});

/**
 * SWORN ConsensusTimeline — the dispute lifecycle stepper:
 * swear → optimistic window → bonded challenge → consensus → slash → read_truth().
 * Pass `steps` ({title,desc,time,tone}) and the index of the `current` step;
 * earlier steps render as done, later as upcoming.
 */
function ConsensusTimeline({
  steps = [],
  current = 0,
  className = "",
  ...rest
}) {
  return /*#__PURE__*/React.createElement("div", _extends({
    className: ["sw-timeline", className].filter(Boolean).join(" ")
  }, rest), steps.map((s, i) => {
    const state = i < current ? "done" : i === current ? "current" : "upcoming";
    return /*#__PURE__*/React.createElement("div", {
      className: "sw-tl-step",
      "data-state": state,
      "data-tone": s.tone || "default",
      key: i
    }, /*#__PURE__*/React.createElement("div", {
      className: "sw-tl-rail"
    }, /*#__PURE__*/React.createElement("div", {
      className: "sw-tl-node"
    }, state === "done" ? /*#__PURE__*/React.createElement("svg", {
      viewBox: "0 0 16 16"
    }, CHECK) : /*#__PURE__*/React.createElement("span", {
      className: "sw-tl-node__num"
    }, i + 1)), /*#__PURE__*/React.createElement("div", {
      className: "sw-tl-line"
    })), /*#__PURE__*/React.createElement("div", {
      className: "sw-tl-body"
    }, /*#__PURE__*/React.createElement("div", {
      className: "sw-tl-title"
    }, s.title, s.time && /*#__PURE__*/React.createElement("span", {
      className: "sw-tl-time"
    }, s.time)), s.desc && /*#__PURE__*/React.createElement("div", {
      className: "sw-tl-desc"
    }, s.desc)));
  }));
}
Object.assign(__ds_scope, { ConsensusTimeline });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/protocol/ConsensusTimeline.jsx", error: String((e && e.message) || e) }); }

// components/protocol/EconomicSettlement.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-settle{font-family:var(--font-sans);border:var(--border-thin) solid var(--border-default);
  border-radius:var(--radius-lg);background:var(--surface-card);overflow:hidden;}
.sw-settle__head{padding:14px 18px;border-bottom:var(--border-thin) solid var(--divider);
  display:flex;align-items:center;gap:8px;font-size:var(--text-label);font-weight:var(--weight-semibold);
  letter-spacing:var(--tracking-label);text-transform:uppercase;color:var(--text-muted);}
.sw-settle__head svg{width:15px;height:15px;stroke:var(--bond);stroke-width:1.75;fill:none;stroke-linecap:round;stroke-linejoin:round;}
.sw-settle__parties{display:grid;grid-template-columns:1fr 1fr;}
.sw-settle__party{padding:16px 18px;display:flex;flex-direction:column;gap:6px;}
.sw-settle__party--win{background:var(--pine-50);}
.sw-settle__party--lose{background:var(--brick-50);border-left:var(--border-thin) solid var(--divider);}
.sw-settle__role{display:flex;align-items:center;gap:6px;font-size:var(--text-caption);font-weight:var(--weight-semibold);
  letter-spacing:0.04em;text-transform:uppercase;}
.sw-settle__party--win .sw-settle__role{color:var(--pine-600);}
.sw-settle__party--lose .sw-settle__role{color:var(--brick-600);}
.sw-settle__addr{font-family:var(--font-mono);font-size:var(--text-caption);color:var(--text-secondary);letter-spacing:var(--tracking-mono);}
.sw-settle__delta{font-family:var(--font-mono);font-size:var(--text-h4);font-weight:var(--weight-medium);
  font-variant-numeric:tabular-nums;letter-spacing:-0.01em;}
.sw-settle__party--win .sw-settle__delta{color:var(--pine-600);}
.sw-settle__party--lose .sw-settle__delta{color:var(--brick-600);}
.sw-settle__foot{display:flex;flex-wrap:wrap;gap:20px;padding:12px 18px;border-top:var(--border-thin) solid var(--divider);}
.sw-settle__kv{display:flex;flex-direction:column;gap:1px;}
.sw-settle__k{font-size:var(--text-micro);text-transform:uppercase;letter-spacing:0.06em;color:var(--text-faint);}
.sw-settle__v{font-family:var(--font-mono);font-size:var(--text-sm);color:var(--text-primary);font-variant-numeric:tabular-nums;}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-settle-css")) {
  const s = document.createElement("style");
  s.id = "sworn-settle-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN EconomicSettlementSummary — the whole economic story of a settled
 * dispute in one component: winner (+delta), loser (slashed −delta), amount
 * slashed, and the protocol fee. Mirrors dispute_summary(assertion_id).
 */
function EconomicSettlement({
  winner,
  loser,
  winnerDelta,
  loserDelta,
  slashed,
  protocolFee,
  unit = "GEN",
  className = "",
  ...rest
}) {
  return /*#__PURE__*/React.createElement("div", _extends({
    className: ["sw-settle", className].filter(Boolean).join(" ")
  }, rest), /*#__PURE__*/React.createElement("div", {
    className: "sw-settle__head"
  }, /*#__PURE__*/React.createElement("svg", {
    viewBox: "0 0 24 24"
  }, /*#__PURE__*/React.createElement("circle", {
    cx: "12",
    cy: "12",
    r: "8.5"
  }), /*#__PURE__*/React.createElement("path", {
    d: "M12 7.5 V16.5 M9.5 9.5 H13.2 a1.6 1.6 0 0 1 0 3.2 H10.8 a1.6 1.6 0 0 0 0 3.2 H14.5"
  })), "Economic settlement"), /*#__PURE__*/React.createElement("div", {
    className: "sw-settle__parties"
  }, /*#__PURE__*/React.createElement("div", {
    className: "sw-settle__party sw-settle__party--win"
  }, /*#__PURE__*/React.createElement("span", {
    className: "sw-settle__role"
  }, "Winner"), /*#__PURE__*/React.createElement("span", {
    className: "sw-settle__addr"
  }, winner), /*#__PURE__*/React.createElement("span", {
    className: "sw-settle__delta"
  }, "+", winnerDelta, " ", /*#__PURE__*/React.createElement("span", {
    style: {
      fontSize: "0.6em",
      color: "var(--text-muted)"
    }
  }, unit))), /*#__PURE__*/React.createElement("div", {
    className: "sw-settle__party sw-settle__party--lose"
  }, /*#__PURE__*/React.createElement("span", {
    className: "sw-settle__role"
  }, "Loser \xB7 slashed"), /*#__PURE__*/React.createElement("span", {
    className: "sw-settle__addr"
  }, loser), /*#__PURE__*/React.createElement("span", {
    className: "sw-settle__delta"
  }, "\u2212", loserDelta, " ", /*#__PURE__*/React.createElement("span", {
    style: {
      fontSize: "0.6em",
      color: "var(--text-muted)"
    }
  }, unit)))), /*#__PURE__*/React.createElement("div", {
    className: "sw-settle__foot"
  }, slashed != null && /*#__PURE__*/React.createElement("div", {
    className: "sw-settle__kv"
  }, /*#__PURE__*/React.createElement("span", {
    className: "sw-settle__k"
  }, "Slashed"), /*#__PURE__*/React.createElement("span", {
    className: "sw-settle__v"
  }, slashed, " ", unit)), protocolFee != null && /*#__PURE__*/React.createElement("div", {
    className: "sw-settle__kv"
  }, /*#__PURE__*/React.createElement("span", {
    className: "sw-settle__k"
  }, "Protocol fee"), /*#__PURE__*/React.createElement("span", {
    className: "sw-settle__v"
  }, protocolFee, " ", unit))));
}
Object.assign(__ds_scope, { EconomicSettlement });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/protocol/EconomicSettlement.jsx", error: String((e && e.message) || e) }); }

// components/protocol/EvidenceViewer.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-evi{font-family:var(--font-sans);border:var(--border-thin) solid var(--border-default);
  border-radius:var(--radius-lg);background:var(--surface-card);overflow:hidden;}
.sw-evi__head{display:flex;align-items:center;gap:8px;padding:12px 16px;border-bottom:var(--border-thin) solid var(--divider);}
.sw-evi__head svg{width:15px;height:15px;stroke:var(--slate-500);stroke-width:1.75;fill:none;stroke-linecap:round;stroke-linejoin:round;}
.sw-evi__title{font-size:var(--text-label);font-weight:var(--weight-semibold);letter-spacing:var(--tracking-label);
  text-transform:uppercase;color:var(--text-muted);}
.sw-evi__src{margin-left:auto;font-family:var(--font-mono);font-size:var(--text-caption);color:var(--text-faint);}
.sw-evi__list{display:flex;flex-direction:column;}
.sw-evi__item{display:grid;grid-template-columns:24px 1fr;gap:12px;padding:12px 16px;
  border-bottom:var(--border-thin) solid var(--divider);}
.sw-evi__item:last-child{border-bottom:none;}
.sw-evi__idx{font-family:var(--font-mono);font-size:var(--text-caption);color:var(--text-faint);
  width:24px;height:24px;border-radius:var(--radius-sm);background:var(--surface-sunken);
  display:flex;align-items:center;justify-content:center;}
.sw-evi__q{font-size:var(--text-sm);color:var(--text-primary);line-height:1.5;}
.sw-evi__meta{display:flex;align-items:center;gap:8px;margin-top:6px;flex-wrap:wrap;}
.sw-evi__url{font-family:var(--font-mono);font-size:var(--text-caption);color:var(--slate-500);
  text-decoration:none;letter-spacing:var(--tracking-mono);}
.sw-evi__url:hover{text-decoration:underline;}
.sw-evi__weight{font-family:var(--font-mono);font-size:var(--text-micro);color:var(--text-muted);
  background:var(--surface-sunken);padding:1px 7px;border-radius:var(--radius-full);}
.sw-evi__foot{padding:10px 16px;background:var(--surface-sunken);font-size:var(--text-caption);
  color:var(--text-muted);display:flex;align-items:center;gap:6px;}
.sw-evi__foot svg{width:13px;height:13px;stroke:var(--pine-500);stroke-width:2;fill:none;stroke-linecap:round;stroke-linejoin:round;}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-evi-css")) {
  const s = document.createElement("style");
  s.id = "sworn-evi-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN EvidenceViewer — the text-rendered evidence that validators reason over,
 * gathered by the deterministic independent-search proxy. Lists each source with
 * its excerpt and a determinism note in the footer.
 */
function EvidenceViewer({
  items = [],
  source = "proxy · per-round pinned",
  deterministic = true,
  className = "",
  ...rest
}) {
  return /*#__PURE__*/React.createElement("div", _extends({
    className: ["sw-evi", className].filter(Boolean).join(" ")
  }, rest), /*#__PURE__*/React.createElement("div", {
    className: "sw-evi__head"
  }, /*#__PURE__*/React.createElement("svg", {
    viewBox: "0 0 24 24"
  }, /*#__PURE__*/React.createElement("path", {
    d: "M6 3 H15 L19 7 V21 H6 Z"
  }), /*#__PURE__*/React.createElement("polyline", {
    points: "15 3 15 7 19 7"
  }), /*#__PURE__*/React.createElement("line", {
    x1: "9",
    y1: "12",
    x2: "16",
    y2: "12"
  }), /*#__PURE__*/React.createElement("line", {
    x1: "9",
    y1: "16",
    x2: "16",
    y2: "16"
  })), /*#__PURE__*/React.createElement("span", {
    className: "sw-evi__title"
  }, "Evidence"), /*#__PURE__*/React.createElement("span", {
    className: "sw-evi__src"
  }, source)), /*#__PURE__*/React.createElement("div", {
    className: "sw-evi__list"
  }, items.map((it, i) => /*#__PURE__*/React.createElement("div", {
    className: "sw-evi__item",
    key: i
  }, /*#__PURE__*/React.createElement("span", {
    className: "sw-evi__idx"
  }, i + 1), /*#__PURE__*/React.createElement("div", null, /*#__PURE__*/React.createElement("div", {
    className: "sw-evi__q"
  }, it.excerpt), /*#__PURE__*/React.createElement("div", {
    className: "sw-evi__meta"
  }, it.url && /*#__PURE__*/React.createElement("a", {
    className: "sw-evi__url",
    href: it.href || "#"
  }, it.url), it.weight && /*#__PURE__*/React.createElement("span", {
    className: "sw-evi__weight"
  }, it.weight)))))), deterministic && /*#__PURE__*/React.createElement("div", {
    className: "sw-evi__foot"
  }, /*#__PURE__*/React.createElement("svg", {
    viewBox: "0 0 24 24"
  }, /*#__PURE__*/React.createElement("path", {
    d: "M12 3 L20 6.5 V12 C20 16.5 16.5 19.5 12 21 C7.5 19.5 4 16.5 4 12 V6.5 Z"
  }), /*#__PURE__*/React.createElement("polyline", {
    points: "9 12 11.5 14.5 15.5 10"
  })), "Deterministic per consensus round \u2014 identical evidence for every validator."));
}
Object.assign(__ds_scope, { EvidenceViewer });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/protocol/EvidenceViewer.jsx", error: String((e && e.message) || e) }); }

// components/protocol/ReadTruthBlock.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-rt{font-family:var(--font-mono);border-radius:var(--radius-lg);overflow:hidden;
  border:var(--border-thin) solid var(--ink-800);background:var(--ink-950);color:var(--ink-150);
  font-size:var(--text-sm);line-height:var(--leading-mono);}
.sw-rt__bar{display:flex;align-items:center;gap:8px;padding:9px 14px;background:var(--ink-900);
  border-bottom:var(--border-thin) solid var(--ink-800);}
.sw-rt__dot{width:9px;height:9px;border-radius:50%;background:var(--ink-700);}
.sw-rt__file{margin-left:6px;font-size:var(--text-caption);color:var(--ink-400);letter-spacing:var(--tracking-mono);}
.sw-rt__body{padding:14px 16px;white-space:pre;overflow-x:auto;}
.sw-rt__ln{display:block;}
.sw-rt__cm{color:var(--ink-500);}
.sw-rt__kw{color:var(--clay-300);}
.sw-rt__fn{color:var(--ochre-400);}
.sw-rt__str{color:var(--pine-400);}
.sw-rt__ret{display:flex;align-items:center;gap:10px;padding:12px 16px;border-top:var(--border-thin) solid var(--ink-800);
  background:var(--ink-900);}
.sw-rt__arrow{color:var(--ink-500);}
.sw-rt__label{font-weight:var(--weight-medium);letter-spacing:0.04em;padding:3px 10px;border-radius:var(--radius-full);font-size:var(--text-caption);}
.sw-rt__label--true{color:#CDE7CF;background:color-mix(in srgb,var(--pine-500) 30%,var(--ink-950));}
.sw-rt__label--false{color:#F0CFC9;background:color-mix(in srgb,var(--brick-500) 30%,var(--ink-950));}
.sw-rt__label--unresolvable{color:var(--ink-200);background:var(--ink-800);}
.sw-rt__gate{margin-left:auto;font-size:var(--text-caption);color:var(--ink-400);}
.sw-rt__gate b{color:var(--ink-100);font-weight:var(--weight-medium);}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-rt-css")) {
  const s = document.createElement("style");
  s.id = "sworn-rt-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN ReadTruthBlock — the signature read_truth() composability visualization:
 * a dark terminal-style block showing a consumer contract reading the settled
 * label to gate its own logic (escrow release, mint, payout). This is how other
 * contracts build on SWORN.
 */
function ReadTruthBlock({
  assertionId = "0x74Cd…9B99",
  result = "true",
  gate,
  file = "consumer_escrow.py",
  className = "",
  ...rest
}) {
  const key = String(result).toLowerCase();
  const RESULTS = {
    true: "TRUE",
    false: "FALSE",
    unresolvable: "UNRESOLVABLE"
  };
  return /*#__PURE__*/React.createElement("div", _extends({
    className: ["sw-rt", className].filter(Boolean).join(" ")
  }, rest), /*#__PURE__*/React.createElement("div", {
    className: "sw-rt__bar"
  }, /*#__PURE__*/React.createElement("span", {
    className: "sw-rt__dot"
  }), /*#__PURE__*/React.createElement("span", {
    className: "sw-rt__dot"
  }), /*#__PURE__*/React.createElement("span", {
    className: "sw-rt__dot"
  }), /*#__PURE__*/React.createElement("span", {
    className: "sw-rt__file"
  }, file)), /*#__PURE__*/React.createElement("div", {
    className: "sw-rt__body"
  }, /*#__PURE__*/React.createElement("span", {
    className: "sw-rt__ln"
  }, /*#__PURE__*/React.createElement("span", {
    className: "sw-rt__cm"
  }, "# gate release on the settled fact")), /*#__PURE__*/React.createElement("span", {
    className: "sw-rt__ln"
  }, /*#__PURE__*/React.createElement("span", {
    className: "sw-rt__kw"
  }, "label"), " = sworn.", /*#__PURE__*/React.createElement("span", {
    className: "sw-rt__fn"
  }, "read_truth"), "(", /*#__PURE__*/React.createElement("span", {
    className: "sw-rt__str"
  }, "\"", assertionId, "\""), ")"), /*#__PURE__*/React.createElement("span", {
    className: "sw-rt__ln"
  }, /*#__PURE__*/React.createElement("span", {
    className: "sw-rt__kw"
  }, "if"), " label == ", /*#__PURE__*/React.createElement("span", {
    className: "sw-rt__str"
  }, "TRUE"), ":"), /*#__PURE__*/React.createElement("span", {
    className: "sw-rt__ln"
  }, "    self.", /*#__PURE__*/React.createElement("span", {
    className: "sw-rt__fn"
  }, "release_escrow"), "()")), /*#__PURE__*/React.createElement("div", {
    className: "sw-rt__ret"
  }, /*#__PURE__*/React.createElement("span", {
    className: "sw-rt__arrow"
  }, "\u2192"), /*#__PURE__*/React.createElement("span", {
    className: `sw-rt__label sw-rt__label--${key}`
  }, RESULTS[key] || String(result).toUpperCase()), /*#__PURE__*/React.createElement("span", {
    className: "sw-rt__gate"
  }, gate || (key === "true" ? /*#__PURE__*/React.createElement(React.Fragment, null, /*#__PURE__*/React.createElement("b", null, "RELEASED"), " \u2014 escrow paid out") : key === "false" ? /*#__PURE__*/React.createElement(React.Fragment, null, /*#__PURE__*/React.createElement("b", null, "REFUNDED"), " \u2014 escrow returned") : /*#__PURE__*/React.createElement(React.Fragment, null, /*#__PURE__*/React.createElement("b", null, "HELD"), " \u2014 awaiting resolution")))));
}
Object.assign(__ds_scope, { ReadTruthBlock });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/protocol/ReadTruthBlock.jsx", error: String((e && e.message) || e) }); }

// components/protocol/ResolutionBadge.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-resbadge{display:inline-flex;align-items:center;gap:10px;font-family:var(--font-sans);
  border:var(--border-thin) solid var(--border-default);border-radius:var(--radius-md);
  padding:8px 14px 8px 10px;background:var(--surface-card);}
.sw-resbadge__mark{display:flex;align-items:center;justify-content:center;width:30px;height:30px;
  border-radius:var(--radius-sm);flex-shrink:0;}
.sw-resbadge__mark svg{width:17px;height:17px;stroke:var(--paper);stroke-width:2.4;fill:none;stroke-linecap:round;stroke-linejoin:round;}
.sw-resbadge__body{display:flex;flex-direction:column;gap:1px;line-height:1.2;}
.sw-resbadge__label{font-family:var(--font-mono);font-size:var(--text-sm);font-weight:var(--weight-medium);color:var(--text-primary);letter-spacing:0.02em;}
.sw-resbadge__meta{font-size:var(--text-caption);color:var(--text-muted);}
.sw-resbadge--true .sw-resbadge__mark{background:var(--pine-500);}
.sw-resbadge--false .sw-resbadge__mark{background:var(--brick-500);}
.sw-resbadge--unresolvable .sw-resbadge__mark{background:var(--ink-500);}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-resbadge-css")) {
  const s = document.createElement("style");
  s.id = "sworn-resbadge-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}
const MARKS = {
  true: /*#__PURE__*/React.createElement("polyline", {
    points: "4,9 8,13 15,4"
  }),
  false: /*#__PURE__*/React.createElement("g", null, /*#__PURE__*/React.createElement("line", {
    x1: "5",
    y1: "5",
    x2: "14",
    y2: "14"
  }), /*#__PURE__*/React.createElement("line", {
    x1: "14",
    y1: "5",
    x2: "5",
    y2: "14"
  })),
  unresolvable: /*#__PURE__*/React.createElement("line", {
    x1: "4",
    y1: "9.5",
    x2: "15",
    y2: "9.5"
  })
};
const NAMES = {
  true: "TRUE",
  false: "FALSE",
  unresolvable: "UNRESOLVABLE"
};

/**
 * SWORN ResolutionBadge — the final, settled verdict of a dispute, shown with
 * a solid mark, the label, and settlement metadata (block, round). Larger and
 * more emphatic than TruthStatus; use it as the headline of a settled assertion.
 */
function ResolutionBadge({
  label = "true",
  meta,
  className = "",
  ...rest
}) {
  const key = String(label).toLowerCase();
  return /*#__PURE__*/React.createElement("div", _extends({
    className: ["sw-resbadge", `sw-resbadge--${key}`, className].filter(Boolean).join(" ")
  }, rest), /*#__PURE__*/React.createElement("span", {
    className: "sw-resbadge__mark",
    "aria-hidden": "true"
  }, /*#__PURE__*/React.createElement("svg", {
    viewBox: "0 0 19 19"
  }, MARKS[key])), /*#__PURE__*/React.createElement("span", {
    className: "sw-resbadge__body"
  }, /*#__PURE__*/React.createElement("span", {
    className: "sw-resbadge__label"
  }, NAMES[key] || String(label).toUpperCase()), meta && /*#__PURE__*/React.createElement("span", {
    className: "sw-resbadge__meta"
  }, meta)));
}
Object.assign(__ds_scope, { ResolutionBadge });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/protocol/ResolutionBadge.jsx", error: String((e && e.message) || e) }); }

// components/protocol/TruthStatus.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-truth{display:inline-flex;align-items:center;gap:8px;font-family:var(--font-mono);
  font-weight:var(--weight-medium);letter-spacing:0.03em;border-radius:var(--radius-full);
  padding:5px 12px 5px 10px;border:var(--border-thin) solid;line-height:1;white-space:nowrap;}
.sw-truth__dot{width:8px;height:8px;border-radius:50%;background:currentColor;flex-shrink:0;box-shadow:0 0 0 3px color-mix(in srgb,currentColor 18%,transparent);}
.sw-truth__glyph{display:flex;}
.sw-truth__glyph svg{width:14px;height:14px;stroke:currentColor;stroke-width:2.4;fill:none;stroke-linecap:round;stroke-linejoin:round;}
.sw-truth--lg{font-size:var(--text-body);padding:8px 16px 8px 13px;}
.sw-truth--sm{font-size:var(--text-caption);padding:3px 9px 3px 8px;}
.sw-truth--true{color:var(--truth-true);background:var(--pine-50);border-color:var(--pine-100);}
.sw-truth--false{color:var(--truth-false);background:var(--brick-50);border-color:var(--brick-100);}
.sw-truth--unresolvable{color:var(--ink-700);background:var(--ink-100);border-color:var(--ink-200);}
.sw-truth--pending{color:var(--truth-pending);background:var(--slate-50);border-color:var(--slate-100);}
.sw-truth--challenged{color:var(--truth-challenged);background:var(--ochre-50);border-color:var(--ochre-100);}
.sw-truth--solid{color:var(--paper);border-color:transparent;}
.sw-truth--solid.sw-truth--true{background:var(--pine-500);}
.sw-truth--solid.sw-truth--false{background:var(--brick-500);}
.sw-truth--solid.sw-truth--unresolvable{background:var(--ink-600);}
.sw-truth--solid.sw-truth--pending{background:var(--slate-500);}
.sw-truth--solid.sw-truth--challenged{background:var(--ochre-500);}
.sw-truth--pending .sw-truth__dot{animation:sw-truth-pulse 1.6s var(--ease-in-out) infinite;}
@keyframes sw-truth-pulse{0%,100%{opacity:1;}50%{opacity:0.4;}}
@media (prefers-reduced-motion:reduce){.sw-truth--pending .sw-truth__dot{animation:none;}}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-truth-css")) {
  const s = document.createElement("style");
  s.id = "sworn-truth-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}
const GLYPHS = {
  true: /*#__PURE__*/React.createElement("polyline", {
    points: "4,9 8,13 15,4"
  }),
  false: /*#__PURE__*/React.createElement("g", null, /*#__PURE__*/React.createElement("line", {
    x1: "5",
    y1: "5",
    x2: "14",
    y2: "14"
  }), /*#__PURE__*/React.createElement("line", {
    x1: "14",
    y1: "5",
    x2: "5",
    y2: "14"
  })),
  unresolvable: /*#__PURE__*/React.createElement("line", {
    x1: "4",
    y1: "9.5",
    x2: "15",
    y2: "9.5"
  }),
  pending: /*#__PURE__*/React.createElement("g", null, /*#__PURE__*/React.createElement("circle", {
    cx: "9.5",
    cy: "9.5",
    r: "6"
  }), /*#__PURE__*/React.createElement("polyline", {
    points: "9.5,6 9.5,9.5 12,11"
  })),
  challenged: /*#__PURE__*/React.createElement("g", null, /*#__PURE__*/React.createElement("path", {
    d: "M9.5 3 L16 15 L3 15 Z"
  }), /*#__PURE__*/React.createElement("line", {
    x1: "9.5",
    y1: "8",
    x2: "9.5",
    y2: "11.5"
  }))
};
const TEXT = {
  true: "TRUE",
  false: "FALSE",
  unresolvable: "UNRESOLVABLE",
  pending: "PENDING",
  challenged: "CHALLENGED"
};

/**
 * SWORN TruthStatus — the signature consensus-label chip. Renders one of the
 * protocol's truth states (TRUE / FALSE / UNRESOLVABLE / PENDING / CHALLENGED)
 * with its color, glyph, and optional pulsing dot. This is SWORN's most
 * recognizable atom — use it everywhere a label is shown.
 */
function TruthStatus({
  label = "pending",
  size = "md",
  solid = false,
  showGlyph = true,
  showDot = false,
  children,
  className = "",
  ...rest
}) {
  const key = String(label).toLowerCase();
  const cls = ["sw-truth", `sw-truth--${key}`, size !== "md" ? `sw-truth--${size}` : "", solid ? "sw-truth--solid" : "", className].filter(Boolean).join(" ");
  return /*#__PURE__*/React.createElement("span", _extends({
    className: cls,
    role: "status"
  }, rest), showDot && /*#__PURE__*/React.createElement("span", {
    className: "sw-truth__dot",
    "aria-hidden": "true"
  }), showGlyph && !showDot && /*#__PURE__*/React.createElement("span", {
    className: "sw-truth__glyph",
    "aria-hidden": "true"
  }, /*#__PURE__*/React.createElement("svg", {
    viewBox: "0 0 19 19"
  }, GLYPHS[key])), /*#__PURE__*/React.createElement("span", null, children || TEXT[key] || String(label).toUpperCase()));
}
Object.assign(__ds_scope, { TruthStatus });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/protocol/TruthStatus.jsx", error: String((e && e.message) || e) }); }

// components/protocol/AssertionCard.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-assert{font-family:var(--font-sans);border:var(--border-thin) solid var(--border-default);
  border-radius:var(--radius-lg);background:var(--surface-card);overflow:hidden;
  transition:border-color var(--duration-fast) var(--ease-standard),box-shadow var(--duration-fast) var(--ease-standard);}
.sw-assert--interactive{cursor:pointer;}
.sw-assert--interactive:hover{border-color:var(--border-strong);box-shadow:var(--shadow-md);}
.sw-assert__top{display:flex;align-items:flex-start;justify-content:space-between;gap:14px;padding:16px 18px 0;}
.sw-assert__id{display:flex;align-items:center;gap:8px;font-family:var(--font-mono);font-size:var(--text-caption);
  color:var(--text-muted);letter-spacing:var(--tracking-mono);}
.sw-assert__id svg{width:13px;height:13px;stroke:currentColor;stroke-width:1.75;fill:none;stroke-linecap:round;stroke-linejoin:round;}
.sw-assert__stmt{padding:10px 18px 14px;font-family:var(--font-serif);font-size:var(--text-h5);
  line-height:1.4;letter-spacing:-0.01em;color:var(--text-primary);}
.sw-assert__meta{display:flex;flex-wrap:wrap;gap:0;border-top:var(--border-thin) solid var(--divider);}
.sw-assert__cell{flex:1;min-width:120px;padding:11px 18px;display:flex;flex-direction:column;gap:2px;
  border-right:var(--border-thin) solid var(--divider);}
.sw-assert__cell:last-child{border-right:none;}
.sw-assert__k{font-size:var(--text-micro);text-transform:uppercase;letter-spacing:0.06em;color:var(--text-faint);}
.sw-assert__v{font-family:var(--font-mono);font-size:var(--text-sm);color:var(--text-primary);font-variant-numeric:tabular-nums;}
.sw-assert__v--bond{color:var(--bond-fg);}
.sw-assert__foot{display:flex;align-items:center;gap:10px;padding:12px 18px;background:var(--surface-sunken);
  border-top:var(--border-thin) solid var(--divider);}
.sw-assert__asserter{display:flex;align-items:center;gap:8px;font-size:var(--text-caption);color:var(--text-muted);}
.sw-assert__actions{margin-left:auto;display:flex;gap:8px;}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-assert-css")) {
  const s = document.createElement("style");
  s.id = "sworn-assert-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN AssertionCard — the flagship protocol component. Presents a sworn
 * statement with its consensus label (via TruthStatus), assertion id, bond,
 * challenge window, asserter, and action slot. This is the primary unit of the
 * SWORN interface — a single contested claim, at a glance.
 */
function AssertionCard({
  id = "0x74Cd…9B99",
  statement,
  label = "pending",
  bond,
  unit = "GEN",
  window: win,
  asserter,
  actions,
  interactive = false,
  className = "",
  ...rest
}) {
  return /*#__PURE__*/React.createElement("div", _extends({
    className: ["sw-assert", interactive ? "sw-assert--interactive" : "", className].filter(Boolean).join(" ")
  }, rest), /*#__PURE__*/React.createElement("div", {
    className: "sw-assert__top"
  }, /*#__PURE__*/React.createElement("span", {
    className: "sw-assert__id"
  }, /*#__PURE__*/React.createElement("svg", {
    viewBox: "0 0 24 24"
  }, /*#__PURE__*/React.createElement("line", {
    x1: "5",
    y1: "9",
    x2: "19",
    y2: "9"
  }), /*#__PURE__*/React.createElement("line", {
    x1: "5",
    y1: "15",
    x2: "19",
    y2: "15"
  }), /*#__PURE__*/React.createElement("line", {
    x1: "10",
    y1: "4",
    x2: "8",
    y2: "20"
  }), /*#__PURE__*/React.createElement("line", {
    x1: "16",
    y1: "4",
    x2: "14",
    y2: "20"
  })), id), /*#__PURE__*/React.createElement(__ds_scope.TruthStatus, {
    label: label,
    size: "sm"
  })), /*#__PURE__*/React.createElement("div", {
    className: "sw-assert__stmt"
  }, statement), /*#__PURE__*/React.createElement("div", {
    className: "sw-assert__meta"
  }, bond != null && /*#__PURE__*/React.createElement("div", {
    className: "sw-assert__cell"
  }, /*#__PURE__*/React.createElement("span", {
    className: "sw-assert__k"
  }, "Bond"), /*#__PURE__*/React.createElement("span", {
    className: "sw-assert__v sw-assert__v--bond"
  }, bond, " ", unit)), win != null && /*#__PURE__*/React.createElement("div", {
    className: "sw-assert__cell"
  }, /*#__PURE__*/React.createElement("span", {
    className: "sw-assert__k"
  }, "Challenge window"), /*#__PURE__*/React.createElement("span", {
    className: "sw-assert__v"
  }, win))), (asserter || actions) && /*#__PURE__*/React.createElement("div", {
    className: "sw-assert__foot"
  }, asserter && /*#__PURE__*/React.createElement("span", {
    className: "sw-assert__asserter"
  }, "Sworn by ", asserter), actions && /*#__PURE__*/React.createElement("span", {
    className: "sw-assert__actions"
  }, actions)));
}
Object.assign(__ds_scope, { AssertionCard });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/protocol/AssertionCard.jsx", error: String((e && e.message) || e) }); }

// components/protocol/ValidatorActivity.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const CSS = `
.sw-val{font-family:var(--font-sans);border:var(--border-thin) solid var(--border-default);
  border-radius:var(--radius-md);background:var(--surface-card);overflow:hidden;}
.sw-val__head{display:flex;align-items:center;justify-content:space-between;gap:12px;
  padding:12px 16px;border-bottom:var(--border-thin) solid var(--divider);}
.sw-val__title{display:flex;align-items:center;gap:8px;font-size:var(--text-label);font-weight:var(--weight-semibold);
  letter-spacing:var(--tracking-label);text-transform:uppercase;color:var(--text-muted);}
.sw-val__title svg{width:15px;height:15px;stroke:var(--slate-500);stroke-width:1.75;fill:none;stroke-linecap:round;stroke-linejoin:round;}
.sw-val__tally{font-family:var(--font-mono);font-size:var(--text-sm);color:var(--text-secondary);}
.sw-val__tally b{color:var(--text-primary);font-weight:var(--weight-medium);}
/* consensus band */
.sw-val__band{display:flex;height:6px;gap:2px;padding:12px 16px 0;}
.sw-val__band span{border-radius:2px;transition:flex var(--duration-slow) var(--ease-out);}
.sw-val__band .b-true{background:var(--pine-500);}
.sw-val__band .b-false{background:var(--brick-500);}
.sw-val__band .b-unres{background:var(--ink-400);}
.sw-val__list{display:flex;flex-direction:column;padding:10px 8px 8px;}
.sw-val__row{display:flex;align-items:center;gap:10px;padding:7px 8px;border-radius:var(--radius-sm);
  transition:background var(--duration-fast);}
.sw-val__row:hover{background:var(--surface-hover);}
.sw-val__id{font-family:var(--font-mono);font-size:var(--text-caption);color:var(--text-secondary);flex:1;letter-spacing:var(--tracking-mono);}
.sw-val__vote{font-family:var(--font-mono);font-size:var(--text-micro);font-weight:var(--weight-medium);
  padding:2px 8px;border-radius:var(--radius-full);letter-spacing:0.04em;}
.sw-val__vote--true{color:var(--pine-600);background:var(--pine-50);}
.sw-val__vote--false{color:var(--brick-600);background:var(--brick-50);}
.sw-val__vote--unresolvable{color:var(--ink-700);background:var(--ink-100);}
.sw-val__weight{font-family:var(--font-mono);font-size:var(--text-micro);color:var(--text-faint);width:52px;text-align:right;}
`;
if (typeof document !== "undefined" && !document.getElementById("sworn-val-css")) {
  const s = document.createElement("style");
  s.id = "sworn-val-css";
  s.textContent = CSS;
  document.head.appendChild(s);
}

/**
 * SWORN ValidatorActivity — the consensus band + per-validator vote roster.
 * Shows how validators converged on a label (the "band"), each validator's
 * vote and stake weight, and the running tally.
 */
function ValidatorActivity({
  validators = [],
  className = "",
  ...rest
}) {
  const tally = validators.reduce((a, v) => {
    const k = String(v.vote).toLowerCase();
    a[k] = (a[k] || 0) + 1;
    return a;
  }, {});
  const t = tally.true || 0,
    f = tally.false || 0,
    u = tally.unresolvable || 0;
  const total = validators.length || 1;
  return /*#__PURE__*/React.createElement("div", _extends({
    className: ["sw-val", className].filter(Boolean).join(" ")
  }, rest), /*#__PURE__*/React.createElement("div", {
    className: "sw-val__head"
  }, /*#__PURE__*/React.createElement("span", {
    className: "sw-val__title"
  }, /*#__PURE__*/React.createElement("svg", {
    viewBox: "0 0 24 24"
  }, /*#__PURE__*/React.createElement("circle", {
    cx: "12",
    cy: "6",
    r: "2.5"
  }), /*#__PURE__*/React.createElement("circle", {
    cx: "5",
    cy: "17",
    r: "2.5"
  }), /*#__PURE__*/React.createElement("circle", {
    cx: "19",
    cy: "17",
    r: "2.5"
  }), /*#__PURE__*/React.createElement("line", {
    x1: "12",
    y1: "8.5",
    x2: "6.5",
    y2: "14.5"
  }), /*#__PURE__*/React.createElement("line", {
    x1: "12",
    y1: "8.5",
    x2: "17.5",
    y2: "14.5"
  }), /*#__PURE__*/React.createElement("line", {
    x1: "7.5",
    y1: "17",
    x2: "16.5",
    y2: "17"
  })), "Validator consensus"), /*#__PURE__*/React.createElement("span", {
    className: "sw-val__tally"
  }, /*#__PURE__*/React.createElement("b", null, t), " true \xB7 ", /*#__PURE__*/React.createElement("b", null, f), " false", u ? /*#__PURE__*/React.createElement(React.Fragment, null, " \xB7 ", /*#__PURE__*/React.createElement("b", null, u), " unres") : null)), /*#__PURE__*/React.createElement("div", {
    className: "sw-val__band",
    role: "img",
    "aria-label": `${t} true, ${f} false, ${u} unresolvable`
  }, t > 0 && /*#__PURE__*/React.createElement("span", {
    className: "b-true",
    style: {
      flex: t
    }
  }), f > 0 && /*#__PURE__*/React.createElement("span", {
    className: "b-false",
    style: {
      flex: f
    }
  }), u > 0 && /*#__PURE__*/React.createElement("span", {
    className: "b-unres",
    style: {
      flex: u
    }
  })), /*#__PURE__*/React.createElement("div", {
    className: "sw-val__list"
  }, validators.map((v, i) => {
    const key = String(v.vote).toLowerCase();
    return /*#__PURE__*/React.createElement("div", {
      className: "sw-val__row",
      key: i
    }, /*#__PURE__*/React.createElement("span", {
      className: "sw-val__id"
    }, v.id), /*#__PURE__*/React.createElement("span", {
      className: `sw-val__vote sw-val__vote--${key}`
    }, String(v.vote).toUpperCase()), v.weight != null && /*#__PURE__*/React.createElement("span", {
      className: "sw-val__weight"
    }, v.weight));
  })));
}
Object.assign(__ds_scope, { ValidatorActivity });
})(); } catch (e) { __ds_ns.__errors.push({ path: "components/protocol/ValidatorActivity.jsx", error: String((e && e.message) || e) }); }

// ui_kits/console/Shell.jsx
try { (() => {
// SWORN Protocol Console — app shell (navbar + sidebar), composes DS primitives.
const {
  Navbar,
  Sidebar,
  Button,
  IconButton,
  Avatar,
  Badge
} = window.SGen_a65e11;
const ShellIcon = (n, s = 18) => React.createElement("i", {
  "data-lucide": n,
  style: {
    width: s,
    height: s
  }
});
function Shell({
  route,
  onRoute,
  children
}) {
  const navItems = active => [{
    title: "Protocol",
    items: [{
      label: "Disputes",
      icon: ShellIcon("gavel"),
      badge: 43,
      active: active === "disputes",
      onClick: () => onRoute("disputes")
    }, {
      label: "Validators",
      icon: ShellIcon("network"),
      onClick: () => onRoute("disputes")
    }, {
      label: "Settlement",
      icon: ShellIcon("coins"),
      onClick: () => onRoute("disputes")
    }, {
      label: "Assertions",
      icon: ShellIcon("file-check"),
      onClick: () => onRoute("disputes")
    }]
  }, {
    title: "Build",
    items: [{
      label: "read_truth()",
      icon: ShellIcon("code"),
      onClick: () => onRoute("disputes")
    }, {
      label: "Docs",
      icon: ShellIcon("book-open"),
      onClick: () => onRoute("disputes")
    }]
  }];
  return /*#__PURE__*/React.createElement("div", {
    style: {
      display: "flex",
      flexDirection: "column",
      height: "100%",
      background: "var(--surface-base)"
    }
  }, /*#__PURE__*/React.createElement(Navbar, {
    brand: /*#__PURE__*/React.createElement("span", {
      style: {
        display: "inline-flex",
        alignItems: "center",
        gap: 9
      }
    }, /*#__PURE__*/React.createElement("img", {
      src: "./assets/mark.png",
      alt: "",
      style: {
        height: 24,
        width: "auto"
      },
      onError: e => {
        e.target.style.display = "none";
      }
    }), /*#__PURE__*/React.createElement("span", {
      style: {
        fontWeight: 600,
        letterSpacing: "0.16em",
        fontSize: 16,
        color: "var(--text-primary)"
      }
    }, "SWORN")),
    links: [{
      label: "Disputes",
      active: true
    }, {
      label: "Validators"
    }, {
      label: "Settlement"
    }, {
      label: "Docs"
    }],
    actions: /*#__PURE__*/React.createElement(React.Fragment, null, /*#__PURE__*/React.createElement(IconButton, {
      icon: ShellIcon("search"),
      label: "Search"
    }), /*#__PURE__*/React.createElement(IconButton, {
      icon: ShellIcon("bell"),
      label: "Notifications"
    }), /*#__PURE__*/React.createElement(Button, {
      size: "sm",
      leadingIcon: ShellIcon("plus", 16),
      onClick: () => onRoute("swear")
    }, "Swear statement"), /*#__PURE__*/React.createElement(Avatar, {
      validator: true,
      hash: window.CONSOLE_DATA.account,
      size: "sm"
    }))
  }), /*#__PURE__*/React.createElement("div", {
    style: {
      display: "flex",
      flex: 1,
      minHeight: 0
    }
  }, /*#__PURE__*/React.createElement(Sidebar, {
    sections: navItems(route === "swear" ? "" : "disputes"),
    footer: /*#__PURE__*/React.createElement("div", {
      style: {
        display: "flex",
        alignItems: "center",
        gap: 8
      }
    }, /*#__PURE__*/React.createElement(Avatar, {
      validator: true,
      hash: window.CONSOLE_DATA.account,
      size: "sm"
    }), /*#__PURE__*/React.createElement("div", {
      style: {
        minWidth: 0
      }
    }, /*#__PURE__*/React.createElement("div", {
      style: {
        fontSize: 13,
        fontWeight: 500,
        color: "var(--text-primary)"
      }
    }, "Validator"), /*#__PURE__*/React.createElement("div", {
      style: {
        fontFamily: "var(--font-mono)",
        fontSize: 11,
        color: "var(--text-muted)",
        overflow: "hidden",
        textOverflow: "ellipsis"
      }
    }, window.CONSOLE_DATA.account)))
  }), /*#__PURE__*/React.createElement("main", {
    style: {
      flex: 1,
      minWidth: 0,
      overflowY: "auto"
    }
  }, children)));
}
window.Shell = Shell;
window.ShellIcon = ShellIcon;
})(); } catch (e) { __ds_ns.__errors.push({ path: "ui_kits/console/Shell.jsx", error: String((e && e.message) || e) }); }

// ui_kits/console/data.js
try { (() => {
// SWORN Protocol Console — mock data (illustrative; not live chain state)
window.CONSOLE_DATA = {
  account: "0xAB12…c4f9",
  metrics: [{
    label: "Bonds custodied",
    value: "12.84",
    unit: "GEN",
    delta: "+0.31",
    direction: "up",
    caption: "across 43 open disputes"
  }, {
    label: "Finalization rate",
    value: "100",
    unit: "%",
    caption: "15/15 graded corpus"
  }, {
    label: "Agreement",
    value: "100",
    unit: "%",
    caption: "decisive & subjective tiers"
  }, {
    label: "Protocol fees",
    value: "0.041",
    unit: "GEN",
    caption: "kept, last 30d"
  }],
  assertions: [{
    id: "0x74Cd…9B99",
    label: "challenged",
    statement: "ETH/USD exceeded 4000 at block 4221908.",
    bond: "0.039000",
    window: "2h 14m left",
    asserter: "0xAB12…c4",
    type: "ONCHAIN_METRIC",
    sworn: "21:44 UTC"
  }, {
    id: "0x41ba…09c2",
    label: "pending",
    statement: "The GenLayer Bradbury testnet produced a block within the last 60 seconds.",
    bond: "0.020000",
    window: "5h 02m left",
    asserter: "0x7788…2a",
    type: "ONCHAIN_METRIC",
    sworn: "19:31 UTC"
  }, {
    id: "0x9d7e…7b31",
    label: "true",
    statement: "Anthropic published the Claude 4 model card on 2025-05-22.",
    bond: "0.039000",
    window: "Finalized",
    asserter: "0xCD34…9f",
    type: "WEB_EVENT",
    sworn: "2d ago"
  }, {
    id: "0x2f10…be44",
    label: "false",
    statement: "The USDC contract was paused on Ethereum mainnet on 2025-06-01.",
    bond: "0.050000",
    window: "Finalized",
    asserter: "0x55aa…10",
    type: "WEB_EVENT",
    sworn: "3d ago"
  }, {
    id: "0xc4d9…1a07",
    label: "unresolvable",
    statement: "The 2025 GENLAYER hackathon was the most influential crypto event of the year.",
    bond: "0.010000",
    window: "Finalized",
    asserter: "0x9f21…7c",
    type: "WEB_EVENT",
    sworn: "4d ago"
  }],
  detail: {
    id: "0x74Cd…9B99",
    statement: "ETH/USD exceeded 4000 at block 4221908.",
    label: "challenged",
    type: "ONCHAIN_METRIC",
    asserter: "0xAB12…c4",
    challenger: "0xEF56…b1",
    timeline: [{
      title: "Sworn under bond",
      desc: "0.039000 GEN custodied into the contract",
      time: "t0 · 21:44"
    }, {
      title: "Optimistic window",
      desc: "Stands as TRUE for free — zero LLM cost",
      time: "+0s"
    }, {
      title: "Bonded challenge",
      desc: "Challenger stakes 0.039000 GEN against the claim",
      time: "+6h 12m"
    }, {
      title: "Consensus round",
      desc: "Validators converge on a label over pinned evidence",
      time: "now"
    }, {
      title: "Slash the loser",
      desc: "Loser's bond slashed; protocol keeps a fee",
      time: "pending",
      tone: "slash"
    }, {
      title: "read_truth()",
      desc: "Consumers read the settled fact to gate escrow",
      time: "pending"
    }],
    validators: [{
      id: "0xAB12…c4f9",
      vote: "true",
      weight: "0.21"
    }, {
      id: "0xCD34…9f02",
      vote: "true",
      weight: "0.18"
    }, {
      id: "0x7788…2a55",
      vote: "true",
      weight: "0.14"
    }, {
      id: "0x1c9b…44de",
      vote: "true",
      weight: "0.11"
    }, {
      id: "0xEF56…b103",
      vote: "false",
      weight: "0.05"
    }],
    evidence: [{
      excerpt: "Block 4221908 header: ETH/USD Chainlink feed read 4013.72 at the pinned block.",
      url: "explorer-bradbury.genlayer.com/block/4221908",
      weight: "pinned"
    }, {
      excerpt: "eth_call to the aggregator (block-pinned) returned 401372000000 (8 decimals).",
      url: "eth_call · aggregator.latestAnswer()",
      weight: "primary"
    }]
  }
};
})(); } catch (e) { __ds_ns.__errors.push({ path: "ui_kits/console/data.js", error: String((e && e.message) || e) }); }

// ui_kits/console/screens.jsx
try { (() => {
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
// SWORN Protocol Console — screens. Composes DS + protocol primitives.
const {
  Card,
  Stat,
  Table,
  Badge,
  Tag,
  Button,
  IconButton,
  Tabs,
  Breadcrumbs,
  Input,
  Textarea,
  Select,
  Slider,
  Alert,
  TruthStatus,
  ResolutionBadge,
  AssertionCard,
  ConsensusTimeline,
  BondStatus,
  ChallengeWindow,
  ValidatorActivity,
  EconomicSettlement,
  EvidenceViewer,
  ReadTruthBlock,
  Avatar
} = window.SGen_a65e11;
const SI = window.ShellIcon;
const PageHead = ({
  eyebrow,
  title,
  sub,
  actions,
  crumbs
}) => /*#__PURE__*/React.createElement("div", {
  style: {
    padding: "26px 34px 0"
  }
}, crumbs && /*#__PURE__*/React.createElement("div", {
  style: {
    marginBottom: 14
  }
}, /*#__PURE__*/React.createElement(Breadcrumbs, {
  items: crumbs
})), /*#__PURE__*/React.createElement("div", {
  style: {
    display: "flex",
    alignItems: "flex-end",
    justifyContent: "space-between",
    gap: 20,
    flexWrap: "wrap"
  }
}, /*#__PURE__*/React.createElement("div", null, eyebrow && /*#__PURE__*/React.createElement("div", {
  style: {
    fontSize: 12,
    fontWeight: 600,
    letterSpacing: "0.09em",
    textTransform: "uppercase",
    color: "var(--text-muted)",
    marginBottom: 8
  }
}, eyebrow), /*#__PURE__*/React.createElement("h1", {
  style: {
    fontFamily: "var(--font-serif)",
    fontWeight: 400,
    fontSize: 40,
    lineHeight: 1.1,
    letterSpacing: "-0.02em",
    color: "var(--text-primary)"
  }
}, title), sub && /*#__PURE__*/React.createElement("p", {
  style: {
    fontSize: 15,
    color: "var(--text-secondary)",
    marginTop: 8,
    maxWidth: 620,
    lineHeight: 1.55
  }
}, sub)), actions));

/* ---------------- Disputes list ---------------- */
function DisputesScreen({
  onOpen,
  onSwear
}) {
  const D = window.CONSOLE_DATA;
  const [tab, setTab] = React.useState("open");
  const open = D.assertions.filter(a => a.label === "challenged" || a.label === "pending");
  const settled = D.assertions.filter(a => ["true", "false", "unresolvable"].includes(a.label));
  const list = tab === "open" ? open : tab === "settled" ? settled : D.assertions;
  return /*#__PURE__*/React.createElement("div", {
    style: {
      paddingBottom: 48
    }
  }, /*#__PURE__*/React.createElement(PageHead, {
    eyebrow: "Bonded dispute layer \xB7 GenLayer",
    title: "Disputes",
    sub: "Contested claims settled with skin in the game. A sworn statement is true until consensus says otherwise.",
    actions: /*#__PURE__*/React.createElement(Button, {
      leadingIcon: SI("plus", 16),
      onClick: onSwear
    }, "Swear statement")
  }), /*#__PURE__*/React.createElement("div", {
    style: {
      display: "grid",
      gridTemplateColumns: "repeat(4, 1fr)",
      gap: 16,
      padding: "24px 34px 0"
    }
  }, D.metrics.map((m, i) => /*#__PURE__*/React.createElement(Card, {
    key: i,
    elevation: "flat",
    padding: "md"
  }, /*#__PURE__*/React.createElement(Stat, _extends({}, m, {
    size: "sm"
  }))))), /*#__PURE__*/React.createElement("div", {
    style: {
      padding: "26px 34px 0"
    }
  }, /*#__PURE__*/React.createElement(Tabs, {
    value: tab,
    onChange: setTab,
    items: [{
      value: "open",
      label: "Open disputes",
      count: open.length
    }, {
      value: "settled",
      label: "Settled",
      count: settled.length
    }, {
      value: "all",
      label: "All"
    }]
  })), /*#__PURE__*/React.createElement("div", {
    style: {
      display: "flex",
      flexDirection: "column",
      gap: 14,
      padding: "20px 34px 0"
    }
  }, list.map(a => /*#__PURE__*/React.createElement(AssertionCard, {
    key: a.id,
    interactive: true,
    onClick: () => onOpen(a.id),
    id: a.id,
    statement: a.statement,
    label: a.label,
    bond: a.bond,
    window: a.window,
    asserter: a.asserter,
    actions: /*#__PURE__*/React.createElement(React.Fragment, null, /*#__PURE__*/React.createElement(Tag, null, a.type), a.label === "challenged" || a.label === "pending" ? /*#__PURE__*/React.createElement(Button, {
      size: "sm",
      variant: "outline",
      trailingIcon: SI("arrow-right", 15),
      onClick: e => {
        e.stopPropagation();
        onOpen(a.id);
      }
    }, "Open") : /*#__PURE__*/React.createElement(Button, {
      size: "sm",
      variant: "ghost",
      trailingIcon: SI("arrow-right", 15),
      onClick: e => {
        e.stopPropagation();
        onOpen(a.id);
      }
    }, "View settlement"))
  }))));
}

/* ---------------- Assertion detail ---------------- */
function DetailScreen({
  onBack
}) {
  const d = window.CONSOLE_DATA.detail;
  return /*#__PURE__*/React.createElement("div", {
    style: {
      paddingBottom: 48
    }
  }, /*#__PURE__*/React.createElement(PageHead, {
    crumbs: [{
      label: "Disputes",
      href: "#"
    }, {
      label: "Open",
      href: "#"
    }, {
      label: d.id,
      mono: true
    }],
    eyebrow: `Assertion · ${d.type}`,
    title: "Challenged assertion",
    actions: /*#__PURE__*/React.createElement("div", {
      style: {
        display: "flex",
        gap: 10
      }
    }, /*#__PURE__*/React.createElement(Button, {
      variant: "secondary",
      leadingIcon: SI("shield-check", 16)
    }, "Support bond"), /*#__PURE__*/React.createElement(Button, {
      variant: "danger",
      leadingIcon: SI("gavel", 16)
    }, "Challenge"))
  }), /*#__PURE__*/React.createElement("div", {
    style: {
      padding: "22px 34px 0"
    }
  }, /*#__PURE__*/React.createElement(Card, {
    elevation: "flat",
    padding: "lg",
    accent: true
  }, /*#__PURE__*/React.createElement("div", {
    style: {
      display: "flex",
      alignItems: "flex-start",
      justifyContent: "space-between",
      gap: 20,
      flexWrap: "wrap"
    }
  }, /*#__PURE__*/React.createElement("p", {
    style: {
      fontFamily: "var(--font-serif)",
      fontSize: 26,
      lineHeight: 1.35,
      letterSpacing: "-0.01em",
      color: "var(--text-primary)",
      maxWidth: 680,
      margin: 0
    }
  }, "\u201C", d.statement, "\u201D"), /*#__PURE__*/React.createElement(TruthStatus, {
    label: d.label,
    size: "lg"
  })), /*#__PURE__*/React.createElement("div", {
    style: {
      display: "flex",
      gap: 26,
      marginTop: 20,
      flexWrap: "wrap",
      fontFamily: "var(--font-mono)",
      fontSize: 13,
      color: "var(--text-secondary)"
    }
  }, /*#__PURE__*/React.createElement("span", null, "asserter ", /*#__PURE__*/React.createElement("b", {
    style: {
      color: "var(--text-primary)",
      fontWeight: 500
    }
  }, d.asserter)), /*#__PURE__*/React.createElement("span", null, "challenger ", /*#__PURE__*/React.createElement("b", {
    style: {
      color: "var(--text-primary)",
      fontWeight: 500
    }
  }, d.challenger)), /*#__PURE__*/React.createElement("span", null, "id ", /*#__PURE__*/React.createElement("b", {
    style: {
      color: "var(--text-primary)",
      fontWeight: 500
    }
  }, d.id))))), /*#__PURE__*/React.createElement("div", {
    style: {
      display: "grid",
      gridTemplateColumns: "1.15fr 1fr",
      gap: 20,
      padding: "20px 34px 0",
      alignItems: "start"
    }
  }, /*#__PURE__*/React.createElement("div", {
    style: {
      display: "flex",
      flexDirection: "column",
      gap: 20
    }
  }, /*#__PURE__*/React.createElement(Card, {
    elevation: "flat",
    eyebrow: "Consensus",
    title: "Dispute lifecycle"
  }, /*#__PURE__*/React.createElement(ConsensusTimeline, {
    current: 3,
    steps: d.timeline
  })), /*#__PURE__*/React.createElement(EvidenceViewer, {
    items: d.evidence,
    source: "proxy \xB7 per-round pinned"
  })), /*#__PURE__*/React.createElement("div", {
    style: {
      display: "flex",
      flexDirection: "column",
      gap: 20
    }
  }, /*#__PURE__*/React.createElement(ChallengeWindow, {
    remaining: 2.23,
    total: 24,
    remainingLabel: "2h 14m",
    startedLabel: "Sworn 21:44",
    endsLabel: "Ends 23:58"
  }), /*#__PURE__*/React.createElement(BondStatus, {
    total: "0.078000",
    atRisk: 0.039,
    protocolFee: "0.000003"
  }), /*#__PURE__*/React.createElement(ValidatorActivity, {
    validators: d.validators
  }), /*#__PURE__*/React.createElement(ReadTruthBlock, {
    assertionId: d.id,
    result: "true"
  }))));
}

/* ---------------- Swear a statement ---------------- */
function SwearScreen({
  onBack
}) {
  const [stmt, setStmt] = React.useState("");
  const [bond, setBond] = React.useState(0.039);
  const [type, setType] = React.useState("ONCHAIN_METRIC");
  return /*#__PURE__*/React.createElement("div", {
    style: {
      paddingBottom: 48
    }
  }, /*#__PURE__*/React.createElement(PageHead, {
    crumbs: [{
      label: "Disputes",
      href: "#"
    }, {
      label: "Swear"
    }],
    eyebrow: "Post under bond",
    title: "Swear a statement",
    sub: "Your statement stands as TRUE for free through the challenge window. If challenged and lost, your bond is slashed."
  }), /*#__PURE__*/React.createElement("div", {
    style: {
      display: "grid",
      gridTemplateColumns: "1.3fr 1fr",
      gap: 24,
      padding: "24px 34px 0",
      alignItems: "start"
    }
  }, /*#__PURE__*/React.createElement(Card, {
    elevation: "flat",
    padding: "lg"
  }, /*#__PURE__*/React.createElement("div", {
    style: {
      display: "flex",
      flexDirection: "column",
      gap: 20
    }
  }, /*#__PURE__*/React.createElement(Textarea, {
    label: "Statement",
    required: true,
    showCount: true,
    maxLength: 280,
    value: stmt,
    onChange: e => setStmt(e.target.value),
    placeholder: "State a claim that can be settled by evidence\u2026"
  }), /*#__PURE__*/React.createElement(Select, {
    label: "Resolution type",
    value: type,
    onChange: e => setType(e.target.value),
    options: [{
      value: "ONCHAIN_METRIC",
      label: "ONCHAIN_METRIC — read chain state"
    }, {
      value: "WEB_EVENT",
      label: "WEB_EVENT — text-rendered evidence"
    }]
  }), /*#__PURE__*/React.createElement(Slider, {
    label: "Bond",
    value: bond,
    min: 0.01,
    max: 0.2,
    step: 0.001,
    onChange: e => setBond(+e.target.value),
    format: v => `${(+v).toFixed(3)} GEN`
  }), /*#__PURE__*/React.createElement(Alert, {
    tone: "warning",
    title: "Your bond is at risk"
  }, "If a bonded challenger wins consensus, ", bond.toFixed(3), " GEN is slashed. Unchallenged, it settles for free."), /*#__PURE__*/React.createElement("div", {
    style: {
      display: "flex",
      justifyContent: "flex-end",
      gap: 10
    }
  }, /*#__PURE__*/React.createElement(Button, {
    variant: "ghost",
    onClick: onBack
  }, "Cancel"), /*#__PURE__*/React.createElement(Button, {
    leadingIcon: SI("shield-check", 16),
    disabled: !stmt.trim()
  }, "Swear under bond")))), /*#__PURE__*/React.createElement("div", {
    style: {
      display: "flex",
      flexDirection: "column",
      gap: 16
    }
  }, /*#__PURE__*/React.createElement("div", {
    style: {
      fontSize: 12,
      fontWeight: 600,
      letterSpacing: "0.09em",
      textTransform: "uppercase",
      color: "var(--text-muted)"
    }
  }, "Preview"), /*#__PURE__*/React.createElement(AssertionCard, {
    id: "0x\u2014new\u2014",
    label: "pending",
    statement: stmt || "Your statement will appear here.",
    bond: bond.toFixed(6),
    window: "24h window",
    asserter: window.CONSOLE_DATA.account
  }), /*#__PURE__*/React.createElement(BondStatus, {
    total: bond.toFixed(6),
    atRisk: 0,
    protocolFee: "0.000003"
  }))));
}
window.DisputesScreen = DisputesScreen;
window.DetailScreen = DetailScreen;
window.SwearScreen = SwearScreen;
})(); } catch (e) { __ds_ns.__errors.push({ path: "ui_kits/console/screens.jsx", error: String((e && e.message) || e) }); }

__ds_ns.Button = __ds_scope.Button;

__ds_ns.IconButton = __ds_scope.IconButton;

__ds_ns.Accordion = __ds_scope.Accordion;

__ds_ns.Avatar = __ds_scope.Avatar;

__ds_ns.AvatarGroup = __ds_scope.AvatarGroup;

__ds_ns.Badge = __ds_scope.Badge;

__ds_ns.Card = __ds_scope.Card;

__ds_ns.EmptyState = __ds_scope.EmptyState;

__ds_ns.Stat = __ds_scope.Stat;

__ds_ns.Table = __ds_scope.Table;

__ds_ns.Tag = __ds_scope.Tag;

__ds_ns.Tooltip = __ds_scope.Tooltip;

__ds_ns.Alert = __ds_scope.Alert;

__ds_ns.Dialog = __ds_scope.Dialog;

__ds_ns.ProgressBar = __ds_scope.ProgressBar;

__ds_ns.Skeleton = __ds_scope.Skeleton;

__ds_ns.Spinner = __ds_scope.Spinner;

__ds_ns.Toast = __ds_scope.Toast;

__ds_ns.Toaster = __ds_scope.Toaster;

__ds_ns.Checkbox = __ds_scope.Checkbox;

__ds_ns.Input = __ds_scope.Input;

__ds_ns.Radio = __ds_scope.Radio;

__ds_ns.RadioGroup = __ds_scope.RadioGroup;

__ds_ns.Select = __ds_scope.Select;

__ds_ns.Slider = __ds_scope.Slider;

__ds_ns.Switch = __ds_scope.Switch;

__ds_ns.Textarea = __ds_scope.Textarea;

__ds_ns.Breadcrumbs = __ds_scope.Breadcrumbs;

__ds_ns.Navbar = __ds_scope.Navbar;

__ds_ns.Sidebar = __ds_scope.Sidebar;

__ds_ns.Tabs = __ds_scope.Tabs;

__ds_ns.AssertionCard = __ds_scope.AssertionCard;

__ds_ns.BondStatus = __ds_scope.BondStatus;

__ds_ns.ChallengeWindow = __ds_scope.ChallengeWindow;

__ds_ns.ConsensusTimeline = __ds_scope.ConsensusTimeline;

__ds_ns.EconomicSettlement = __ds_scope.EconomicSettlement;

__ds_ns.EvidenceViewer = __ds_scope.EvidenceViewer;

__ds_ns.ReadTruthBlock = __ds_scope.ReadTruthBlock;

__ds_ns.ResolutionBadge = __ds_scope.ResolutionBadge;

__ds_ns.TruthStatus = __ds_scope.TruthStatus;

__ds_ns.ValidatorActivity = __ds_scope.ValidatorActivity;

})();
