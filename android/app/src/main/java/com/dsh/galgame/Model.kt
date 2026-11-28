package com.dsh.galgame

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject

data class ThemeConfig(
    val background: String = "#070B14",
    val surface: String = "#141C30",
    val surfaceAlt: String = "#1D2742",
    val accent: String = "#E8C37A",
    val text: String = "#F4F7FF",
    val muted: String = "#93A0C0",
    val danger: String = "#E07A7A",
    val cornerDp: Int = 16,
)

data class TypeConfig(
    val textSp: Float = 18f,
    val speakerSp: Float = 16f,
    val minTextSp: Float = 14f,
    val maxTextSp: Float = 20f,
    val lineHeight: Float = 1.45f,
)

data class EntryButton(val id: String, val label: String, val icon: String, val action: String)
data class SaveField(val key: String, val label: String, val enabled: Boolean)
data class SaveConfig(val slots: Int = 6, val fields: List<SaveField> = emptyList(), val thumbnail: Boolean = true)
data class GestureConfig(
    val tap: String = "nextPage",
    val longPress: String = "clearText",
    val swipeLeft: String = "prevPage",
    val swipeRight: String = "none",
    val swipeUp: String = "menu",
    val swipeDown: String = "menu",
)

data class CharacterDef(
    val id: String,
    val name: String,
    val image: String,
    val anchorX: Float = 0.5f,
    val anchorY: Float = 1f,
    val scale: Float = 1f,
)

data class BackgroundDef(val id: String, val image: String, val title: String)
data class CgDef(val id: String, val image: String, val order: Int, val title: String)

data class StoryLine(
    val speaker: String = "",
    val text: String = "",
    val bg: String? = null,
    val chara: String? = null,
    val cg: String? = null,
    val voice: String? = null,
    val scale: Int = 0,
)

data class Choice(val text: String, val next: String)
data class StoryNode(
    val id: String,
    val title: String,
    val bg: String? = null,
    val lines: List<StoryLine> = emptyList(),
    val choices: List<Choice> = emptyList(),
    val next: String? = null,
    val lineCount: Int = lines.size,
)

data class RouteInfo(
    val id: String,
    val label: String,
    val startPage: Int = 0,
    val endPage: Int = 0,
    val character: String = "",
    val cgPrefix: String = "",
    val nodeIds: List<String> = emptyList(),
)

data class ResourcePack(
    val title: String,
    val subtitle: String,
    val version: String,
    val startNode: String,
    val theme: ThemeConfig,
    val type: TypeConfig,
    val entryButtons: List<EntryButton>,
    val saveConfig: SaveConfig,
    val gestures: GestureConfig,
    val characters: Map<String, CharacterDef>,
    val backgrounds: Map<String, BackgroundDef>,
    val cgList: List<CgDef>,
    val cgMap: Map<String, CgDef>,
    val nodes: Map<String, StoryNode>,
    val routes: List<RouteInfo> = emptyList(),
    val fontFile: String? = null,
)

object PackLoader {
    private const val ROOT = "resource-pack"

    fun load(context: Context): ResourcePack {
        val manifest = JSONObject(read(context, "$ROOT/manifest.json"))
        val themeJson = manifest.optJSONObject("theme") ?: JSONObject()
        val typeJson = manifest.optJSONObject("typography") ?: JSONObject()
        val theme = ThemeConfig(
            background = themeJson.optString("background", "#070B14"),
            surface = themeJson.optString("surface", "#141C30"),
            surfaceAlt = themeJson.optString("surfaceAlt", "#1D2742"),
            accent = themeJson.optString("accent", "#E8C37A"),
            text = themeJson.optString("text", "#F4F7FF"),
            muted = themeJson.optString("muted", "#93A0C0"),
            danger = themeJson.optString("danger", "#E07A7A"),
            cornerDp = themeJson.optInt("cornerDp", 16),
        )
        val type = TypeConfig(
            textSp = typeJson.optDouble("textSp", 18.0).toFloat().coerceIn(10f, 20f),
            speakerSp = typeJson.optDouble("speakerSp", 16.0).toFloat().coerceIn(10f, 20f),
            minTextSp = typeJson.optDouble("minTextSp", 14.0).toFloat().coerceIn(10f, 20f),
            maxTextSp = typeJson.optDouble("maxTextSp", 20.0).toFloat().coerceIn(10f, 20f),
            lineHeight = typeJson.optDouble("lineHeight", 1.45).toFloat().coerceIn(1f, 2.2f),
        )

        val buttons = mutableListOf<EntryButton>()
        manifest.optJSONObject("entry")?.optJSONArray("buttons")?.let { arr ->
            for (i in 0 until arr.length()) {
                val o = arr.getJSONObject(i)
                buttons += EntryButton(
                    o.optString("id", "btn$i"),
                    o.optString("label", "按钮$i"),
                    o.optString("icon", ""),
                    o.optString("action", o.optString("id", "none")),
                )
            }
        }
        if (buttons.isEmpty()) {
            buttons += EntryButton("start", "开始游戏", "▶", "start")
            buttons += EntryButton("save", "存档", "▣", "save")
            buttons += EntryButton("cg", "CG", "◈", "cg")
            buttons += EntryButton("story", "剧情", "⌘", "story")
        }

        val saveJson = JSONObject(read(context, "$ROOT/saves.json"))
        val manifestSave = manifest.optJSONObject("save")
        val fields = mutableListOf<SaveField>()
        saveJson.optJSONArray("fields")?.let { arr ->
            for (i in 0 until arr.length()) {
                val o = arr.getJSONObject(i)
                fields += SaveField(o.optString("key"), o.optString("label", o.optString("key")), o.optBoolean("enabled", true))
            }
        }
        val saveConfig = SaveConfig(
            slots = saveJson.optInt("slots", manifestSave?.optInt("slots", 6) ?: 6).coerceIn(1, 32),
            fields = fields,
            thumbnail = saveJson.optBoolean("thumbnail", manifestSave?.optBoolean("thumbnail", true) ?: true),
        )

        val gesturesJson = manifest.optJSONObject("gestures") ?: JSONObject()
        val gestures = GestureConfig(
            tap = gesturesJson.optString("tap", "nextPage"),
            longPress = gesturesJson.optString("longPress", "clearText"),
            swipeLeft = gesturesJson.optString("swipeLeft", "prevPage"),
            swipeRight = gesturesJson.optString("swipeRight", "none"),
            swipeUp = gesturesJson.optString("swipeUp", "menu"),
            swipeDown = gesturesJson.optString("swipeDown", "menu"),
        )

        val characters = LinkedHashMap<String, CharacterDef>()
        JSONObject(read(context, "$ROOT/characters.json")).optJSONArray("characters")?.let { arr ->
            for (i in 0 until arr.length()) {
                val o = arr.getJSONObject(i)
                val id = o.optString("id")
                if (id.isNotBlank()) {
                    characters[id] = CharacterDef(
                        id = id,
                        name = o.optString("name", id),
                        image = o.optString("image"),
                        anchorX = o.optDouble("anchorX", 0.5).toFloat(),
                        anchorY = o.optDouble("anchorY", 1.0).toFloat(),
                        scale = o.optDouble("scale", 1.0).toFloat(),
                    )
                }
            }
        }

        val backgrounds = LinkedHashMap<String, BackgroundDef>()
        JSONObject(read(context, "$ROOT/backgrounds.json")).optJSONArray("backgrounds")?.let { arr ->
            for (i in 0 until arr.length()) {
                val o = arr.getJSONObject(i)
                val id = o.optString("id")
                if (id.isNotBlank()) backgrounds[id] = BackgroundDef(id, o.optString("image"), o.optString("title", id))
            }
        }

        val cgList = mutableListOf<CgDef>()
        JSONObject(read(context, "$ROOT/cg.json")).optJSONArray("cg")?.let { arr ->
            for (i in 0 until arr.length()) {
                val o = arr.getJSONObject(i)
                cgList += CgDef(
                    o.optString("id", "cg$i"), o.optString("image"),
                    o.optInt("order", i + 1), o.optString("title", "CG ${i + 1}"),
                )
            }
        }
        cgList.sortBy { it.order }
        val cgMap = cgList.associateBy { it.id }

        val scriptIndex = readOptional(context, "$ROOT/script-index.json")?.let { JSONObject(it) }
        val script = scriptIndex ?: JSONObject(read(context, "$ROOT/script.json"))
        val lazyScript = scriptIndex != null
        val nodes = LinkedHashMap<String, StoryNode>()
        script.optJSONArray("nodes")?.let { arr ->
            for (i in 0 until arr.length()) {
                val o = arr.getJSONObject(i)
                val id = o.optString("id")
                if (id.isBlank()) continue
                val lines = mutableListOf<StoryLine>()
                if (!lazyScript) {
                    o.optJSONArray("lines")?.let { la ->
                        for (j in 0 until la.length()) {
                            lines += parseLine(la.getJSONObject(j))
                        }
                    }
                }
                val choices = mutableListOf<Choice>()
                o.optJSONArray("choices")?.let { ca ->
                    for (j in 0 until ca.length()) {
                        val co = ca.getJSONObject(j)
                        choices += Choice(co.optString("text", "选项${j + 1}"), co.optString("next", ""))
                    }
                }
                nodes[id] = StoryNode(
                    id = id,
                    title = o.optString("title", id),
                    bg = o.optString("bg", "").ifBlank { null },
                    lines = lines,
                    choices = choices,
                    next = o.optString("next", "").ifBlank { null },
                    lineCount = if (lazyScript) o.optInt("lineCount", 0) else lines.size,
                )
            }
        }

        val routes = mutableListOf<RouteInfo>()
        readOptional(context, "$ROOT/routes.json")?.let { text ->
            runCatching {
                val root = JSONObject(text)
                fun parseRoute(o: JSONObject): RouteInfo {
                    val ids = mutableListOf<String>()
                    o.optJSONArray("nodeIds")?.let { arr ->
                        for (i in 0 until arr.length()) ids += arr.optString(i)
                    }
                    return RouteInfo(
                        id = o.optString("id", "route"),
                        label = o.optString("label", o.optString("id", "路线")),
                        startPage = o.optInt("startPage", 0),
                        endPage = o.optInt("endPage", 0),
                        character = o.optString("character", ""),
                        cgPrefix = o.optString("cgPrefix", ""),
                        nodeIds = ids,
                    )
                }
                root.optJSONObject("common")?.let { routes += parseRoute(it) }
                root.optJSONArray("routes")?.let { arr ->
                    for (i in 0 until arr.length()) routes += parseRoute(arr.getJSONObject(i))
                }
            }
        }

        val start = script.optString("start", manifest.optString("startNode", "start"))
        return ResourcePack(
            title = manifest.optString("title", "Galgame"),
            subtitle = manifest.optString("subtitle", ""),
            version = manifest.optString("version", "1.0"),
            startNode = if (nodes.containsKey(start)) start else nodes.keys.firstOrNull() ?: start,
            theme = theme,
            type = type,
            entryButtons = buttons,
            saveConfig = saveConfig,
            gestures = gestures,
            characters = characters,
            backgrounds = backgrounds,
            cgList = cgList,
            cgMap = cgMap,
            nodes = nodes,
            routes = routes,
            fontFile = manifest.optString("font", "").ifBlank { null },
        )
    }

    private fun read(context: Context, path: String): String =
        context.assets.open(path).bufferedReader(Charsets.UTF_8).use { it.readText() }

    private fun readOptional(context: Context, path: String): String? =
        runCatching { read(context, path) }.getOrNull()

    fun parseLine(lo: JSONObject): StoryLine = StoryLine(
        speaker = lo.optString("speaker", ""),
        text = lo.optString("text", ""),
        bg = lo.optString("bg", "").ifBlank { null },
        chara = lo.optString("chara", "").ifBlank { null },
        cg = lo.optString("cg", "").ifBlank { null },
        voice = lo.optString("voice", "").ifBlank { null },
        scale = lo.optInt("scale", 0),
    )
}
