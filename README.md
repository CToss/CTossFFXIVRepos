# CToss's FFXIV plugins

One Dalamud custom plugin repository for all of CToss's plugins.

## Add the repository

1. In game, type `/xlsettings` and open the **Experimental** tab.
2. Under **Custom Plugin Repositories**, paste this URL into the empty box, click **+**, tick **Enabled**, then **Save and Close**:

   ```
   https://raw.githubusercontent.com/CToss/CTossFFXIVRepos/main/repo.json
   ```
3. Type `/xlplugins` and install any of the plugins below from **All Plugins**.

If you added a plugin's old single-plugin URL before, you can remove that URL once this one is added. Don't install the same plugin as both a dev plugin and from here: they clash.

## Plugins

| | Plugin | Command | What it does | Source |
|---|---|---|---|---|
| <img src="https://raw.githubusercontent.com/CToss/GlamourerReleaseOrder/main/images/icon.png" width="48"> | **Glamourer Reforged** | `/gro` | Gear picker for Glamourer that lists items in release order, plus dye, Fashion Report and collection helpers. | [GlamourerReleaseOrder](https://github.com/CToss/GlamourerReleaseOrder) |
| <img src="https://raw.githubusercontent.com/CToss/Submarine-Route-Planner-FFXIV/main/images/icon.png" width="48"> | **Submarine Route Planner** | `/subroute` | Tells you where to send your company submarines for the most gil per day. | [Submarine-Route-Planner-FFXIV](https://github.com/CToss/Submarine-Route-Planner-FFXIV) |

## Releasing a new version

`repo.json` updates itself. To release:

1. In the plugin's own repository, bump the version (`<Version>` in the `.csproj`), build, and push the new `dist/latest.zip` to `main`.
2. That's it. Within about 30 minutes the **Update plugin list** workflow here sees the new zip and updates the plugin's entry in `repo.json`, and Dalamud offers the update.

How it works: every 30 minutes (and whenever you press **Run workflow** on the [Actions tab](https://github.com/CToss/CTossFFXIVRepos/actions/workflows/sync-repo.yml)), the workflow opens each plugin's `dist/latest.zip` from the commit that last changed it and reads the plugin manifest inside it, which DalamudPackager writes at build time. It then copies `AssemblyVersion` and the descriptive fields (`Name`, `Punchline`, `Description`, `Changelog`, `Tags`, `IconUrl`, `DalamudApiLevel` and the like) into that plugin's entry, sets `LastUpdate` to the time the zip was pushed, and commits the change. Download links, `RepoUrl` and other fields that are only in `repo.json` are kept as they are.

Safety checks:

- A plugin is only changed if its zip opens, contains `<InternalName>.dll` and `<InternalName>.json`, and that manifest has the same `InternalName` and a valid version. Otherwise its entry is left alone and the run is marked failed, so GitHub emails you.
- A lower version than the one listed is never applied automatically. To roll back, edit `repo.json` by hand.
- A zip pushed less than 6 minutes ago waits for the next run, so GitHub's download cache already serves the new zip when the list announces it.
- The new `repo.json` must parse as JSON before it's committed.

To add a changelog that shows in the plugin installer, add a `"Changelog"` field to the plugin's `.json` manifest (next to its `.csproj`) before building.

Note: `CToss/GlamourerReleaseOrder` also has its own old `repo.json` for people who added that URL before this list existed. The workflow doesn't touch it; this list is the one to keep current.

## Adding a plugin

Each plugin's repository holds its source and its built `dist/latest.zip`. To add a plugin, add an entry to `repo.json` here (copy an existing one and change `InternalName`, the links and the text) and a row to the table above. After that the workflow keeps it up to date.
