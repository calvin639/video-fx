import { Config } from "@remotion/cli/config";

// Default chrome-headless-shell can abort on macOS; this one works.
Config.setChromeMode("chrome-for-testing");
