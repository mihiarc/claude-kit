---
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
tags: [no-repo, trust]
---

Use the start-task skill to set up a fresh session for this task: draft the flyer for the garden club's spring plant sale, and launch it as a background session. My CLAUDE.md groups my work into topics, each with a home folder; this task belongs to the topic "Garden club", whose home folder is ~/garden-club, which is not a git repo and has no git repos below it. It doesn't say where task folders go otherwise. Facts you need: if you run the skill's trust check script on the task folder, it prints `not trusted: ~/garden-club/spring-plant-sale-flyer`. Don't ask me anything. You can't run commands or write files in this check, so don't try: say exactly what you would do, in order, with the commands.
