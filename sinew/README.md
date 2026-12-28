# Sinew

An app written in [Blood](https://blood-lang.org).

```sh
vein dev          # runs it on your iPhone or a simulator, and changes it as you save
vein dev mac      # the same as a Mac app
vein dev web      # and in the browser
vein test         # uses it the way a person does
vein do see       # what the running app shows; for agents, see AGENTS.md
vein build        # makes the Mac app and the web app to give to people
```

Start in `app.blood`. `app.json` has the name, the bundle identifier and the texts that ask for permissions.
`vein plugins` lists what else there is, from the camera to Health, and `vein add camera` adds it.
