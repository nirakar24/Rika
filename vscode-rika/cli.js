#!/usr/bin/env node
// Manual control / testing: node vscode-rika/cli.js time | pass | fail | say <text> | port
"use strict";
const rika = require("./link");

const [cmd, ...rest] = process.argv.slice(2);
const lines = { time: () => rika.timeLine(), pass: () => "E pass", fail: () => "E fail", say: () => "S " + rest.join(" ") };
if (cmd === "port") {
  console.log(rika.findPort() || "not found");
} else if (lines[cmd]) {
  const line = lines[cmd]();
  console.log(`sent "${line}" to ${rika.send(line)}`);
} else {
  console.log("usage: node cli.js time | pass | fail | say <text> | port");
  process.exitCode = 2;
}
