import { Config } from "@remotion/cli/config";

// Default chrome-headless-shell can abort on macOS; this one works.
Config.setChromeMode("chrome-for-testing");
Config.setEntryPoint("src/index.ts");
Config.setVideoImageFormat("jpeg");
Config.setOverwriteOutput(true);
