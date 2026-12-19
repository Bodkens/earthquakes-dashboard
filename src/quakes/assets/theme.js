/* Applies the theme before the page is drawn, and resolves the display settings for Dash. */

(function () {
  const deviceDark = window.matchMedia("(prefers-color-scheme: dark)");

  /** Set the theme of the page and return whether it is dark. */
  function applyTheme(theme) {
    const dark = theme === "dark" || (theme !== "light" && deviceDark.matches);
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    return dark;
  }

  /** Return the theme saved by the "settings" store, if there is one. */
  function savedTheme() {
    try {
      return JSON.parse(window.localStorage.getItem("settings"))?.theme;
    } catch {
      return undefined;
    }
  }

  applyTheme(savedTheme());

  deviceDark.addEventListener("change", () => {
    window.dash_clientside.set_props("device-theme", { data: deviceDark.matches });
  });

  window.dash_clientside = window.dash_clientside || {};
  window.dash_clientside.display = {
    /** Return the data of the "display" store. The device theme only triggers the callback. */
    resolve(settings, _deviceTheme) {
      const { theme, timezone, units } = settings || {};
      const localTimezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
      return {
        dark: applyTheme(theme),
        timezone: timezone === "local" ? localTimezone : "UTC",
        units,
        local_timezone: localTimezone,
      };
    },
  };
})();
