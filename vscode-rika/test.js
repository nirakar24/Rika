// node vscode-rika/test.js : checks which terminal commands count as builds
"use strict";
const { isBuild } = require("./commands");
const re = { test: (c) => isBuild(c) };
const yes = ["python main.py", "py -3 app.py", "npm test", "npm run build", "pytest -q", "cargo run", "node index.js",
  "g++ a.cpp -o a", "javac Main.java", "go test ./...", "make", "dotnet build", "./gradlew build", "pnpm dev",
  "./a.out", ".\\main.exe", "g++ a.cpp && ./a.out", "../bin/app --x", "flutter run", "mix test", "sbt run",
  "julia s.jl", "Rscript a.R", "zig build", "lua x.lua", "stack build"];
const no = ["ls", "cd src", "git status", 'git commit -m "fix"', "code .", "clear", "echo hi", "mkdir build",
  "cat package.json", "cd cargo-stuff", "cd ./src", "cd ..\\app", "ls ./build", "code ./notes.md"];
const bad = [...yes.filter((c) => !re.test(c)).map((c) => "missed: " + c), ...no.filter((c) => re.test(c)).map((c) => "false hit: " + c)];
if (bad.length) {
  console.log(bad.join("\n"));
  process.exit(1);
}
console.log(`filter ok: ${yes.length} builds matched, ${no.length} others ignored`);
