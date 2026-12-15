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

## Adding or updating a plugin

Each plugin's repository holds its source and its built `dist/latest.zip`. `repo.json` here lists one entry per plugin. For a new version, update the plugin's zip in its own repository, then set that entry's `AssemblyVersion` and `LastUpdate` here.
