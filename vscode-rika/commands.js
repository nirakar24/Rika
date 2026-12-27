// Which terminal commands count as a build / test / run (so `ls`, `cd`, `git` don't make Rika react).
"use strict";

// (?<!..)/(?!..) instead of \b: \b doesn't work after "g++" (+ isn't a word char).
// Second alternative: running a local program/script directly (./a.out, .\main.exe, ../bin/app).
const DEFAULT_PATTERN =
  "(?<![\\w-])(python3?|py|pip|node|npm|npx|pnpm|yarn|bun|deno|tsc|tsx|ts-node|jest|vitest|pytest|tox|uv|poetry|" +
  "cargo|rustc|go|make|cmake|ninja|gcc|g\\+\\+|clang\\+?\\+?|javac?|mvn|gradlew?|kotlinc?|dotnet|msbuild|csc|" +
  "ruby|rspec|rake|php|composer|swift|bazel|ctest|dart|flutter|mix|elixir|sbt|scala|ghc|stack|cabal|julia|" +
  "Rscript|lua|perl|zig)(?![\\w-])" +
  "|(^|[\\s;&|(])\\.{1,2}[\\\\/][^\\s]+";

// cd/ls/cat/code... followed by a ./path are not runs
const NOT_A_RUN = /^\s*(cd|ls|dir|cat|type|code|start|explorer|mkdir|rm|del|cp|mv|git)\b/i;

function isBuild(cmd, custom) {
  let re;
  try {
    re = new RegExp(custom || DEFAULT_PATTERN, "i");
  } catch {
    re = new RegExp(DEFAULT_PATTERN, "i");
  }
  return re.test(cmd) && !(NOT_A_RUN.test(cmd) && !/&&|;|\|/.test(cmd));
}

module.exports = { DEFAULT_PATTERN, isBuild };
