package com.dsh.galgame

import android.app.Activity
import android.content.Context
import android.view.WindowManager
import androidx.activity.compose.BackHandler
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.withContext

sealed interface Screen {
    data object Entry : Screen
    data object Game : Screen
    data object Menu : Screen
    data object CG : Screen
    data object Save : Screen
    data object Story : Screen
    data object Settings : Screen
    data object More : Screen
}

data class GameState(
    val nodeId: String,
    val lineIndex: Int = 0,
    val page: Int = 0,
    val cleared: Boolean = false,
)

@Composable
fun GalgameRoot(context: Context, activity: Activity) {
    var pack by remember { mutableStateOf<ResourcePack?>(null) }
    var error by remember { mutableStateOf<String?>(null) }

    LaunchedEffect(Unit) {
        runCatching { withContext(Dispatchers.IO) { PackLoader.load(context) } }
            .onSuccess { pack = it }
            .onFailure { error = it.message ?: it.javaClass.simpleName }
    }

    val p = pack
    if (p == null) {
        Box(Modifier.fillMaxSize().background(Color(0xFF070B14)), contentAlignment = Alignment.Center) {
            if (error == null) CircularProgressIndicator(color = Color(0xFFD495D4))
            else Text("资源包加载失败\n$error", color = Color.White, fontSize = 13.sp, textAlign = TextAlign.Center, modifier = Modifier.padding(20.dp))
        }
        return
    }

    val images = remember { ImageStore(context) }
    val saves = remember { SaveStore(context) }
    val scriptStore = remember(p) { ScriptStore(context, p) }
    val settingsStore = remember { SettingsStore(context) }
    var settings by remember { mutableStateOf(settingsStore.load()) }

    var screen by remember { mutableStateOf<Screen>(Screen.Entry) }
    var game by remember { mutableStateOf<GameState?>(null) }
    var cgIndex by remember { mutableIntStateOf(0) }
    var saveMode by remember { mutableStateOf("load") }
    var fastForward by remember { mutableStateOf(false) }
    var fastBackward by remember { mutableStateOf(false) }
    var autoPlay by remember { mutableStateOf(false) }
    var toast by remember { mutableStateOf<String?>(null) }
    var lastBackAt by remember { mutableLongStateOf(0L) }

    LaunchedEffect(toast) {
        if (toast != null) { delay(1600); toast = null }
    }
    LaunchedEffect(screen, settings.screenAlwaysOn, settings.screenBrightness) {
        val win = activity.window
        if (screen == Screen.Game) {
            val lp = win.attributes
            lp.screenBrightness = settings.screenBrightness / 100f
            win.attributes = lp
            if (settings.screenAlwaysOn) win.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
            else win.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        } else {
            val lp = win.attributes
            lp.screenBrightness = WindowManager.LayoutParams.BRIGHTNESS_OVERRIDE_NONE
            win.attributes = lp
            win.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        }
    }

    fun go(target: String) {
        if (target.isBlank()) return
        val parts = target.split("#", limit = 2)
        val nodeId = parts[0]
        val line = parts.getOrNull(1)?.toIntOrNull() ?: 0
        if (!p.nodes.containsKey(nodeId)) { toast = "找不到剧情节点：$nodeId"; return }
        game = GameState(nodeId, line)
        saves.markRead(nodeId)
        screen = Screen.Game
    }

    fun quickSave() {
        val g = game
        if (g == null) { toast = "还没有进行中的游戏"; return }
        val node = p.nodes[g.nodeId]
        saves.save(
            SaveSlot(
                index = 31,
                time = System.currentTimeMillis(),
                nodeId = g.nodeId,
                nodeTitle = node?.title ?: g.nodeId,
                lineIndex = g.lineIndex,
                thumbnail = node?.bg?.let { p.backgrounds[it]?.image },
            ),
        )
        toast = "快速存档完成"
    }

    fun quickLoad() {
        val s = saves.loadAll(32).getOrNull(31) ?: return
        if (!s.exists) { toast = "还没有快速存档"; return }
        game = GameState(s.nodeId, s.lineIndex)
        saves.markRead(s.nodeId)
        screen = Screen.Game
        toast = "快速读档完成"
    }

    GalgameTheme(p) {
        BackHandler {
            if (screen == Screen.Entry) {
                // 主页面单次返回/右滑不退出，1.6 秒内再返回一次才退出。
                val now = System.currentTimeMillis()
                if (now - lastBackAt in 1..1600) {
                    activity.finish()
                } else {
                    lastBackAt = now
                    toast = "再按一次返回退出"
                }
            } else {
                // 游戏内任何页面返回：停止自动/快进，回到主页面
                autoPlay = false
                fastForward = false
                fastBackward = false
                screen = Screen.Entry
            }
        }
        Box(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
            when (screen) {
                Screen.Entry -> EntryScreen(p, images, onAction = { action ->
                    when (action) {
                        "start" -> go(p.startNode)
                        "continue" -> {
                            val latest = saves.latestSlot()
                            if (latest == null) toast = "还没有存档"
                            else {
                                game = GameState(latest.nodeId, latest.lineIndex)
                                saves.markRead(latest.nodeId)
                                screen = Screen.Game
                            }
                        }
                        "save" -> { saveMode = "load"; screen = Screen.Save }
                        "cg" -> { cgIndex = 0; screen = Screen.CG }
                        "story" -> screen = Screen.Story
                        "more" -> screen = Screen.More
                        "settings" -> screen = Screen.Settings
                        else -> toast = "未配置的入口动作：$action"
                    }
                })

                Screen.Game -> {
                    // 命运石之门这类作品的文字是 PUA 编码，必须用包里自带的字体渲染
                    // 包里带字体（命运石之门这类 PUA 编码文本）时，正文用该字体渲染。
                    // 字体随作品不同（每部的 PUA 映射不一样），所以从 assets 读，不能写死资源。
                    val packFont: FontFamily? = remember(p.fontFile) {
                        p.fontFile?.let { path ->
                            runCatching {
                                @OptIn(androidx.compose.ui.text.ExperimentalTextApi::class)
                                val f = Font(assetManager = context.assets,
                                             path = "resource-pack/$path")
                                FontFamily(f)
                            }.getOrNull()
                        }
                    }
                    val g = game ?: GameState(p.startNode).also { game = it }
                    GameScreen(
                        pack = p,
                        images = images,
                        scriptStore = scriptStore,
                        saves = saves,
                        settings = settings,
                        state = g,
                        fastForward = fastForward,
                        fastBackward = fastBackward,
                        autoPlay = autoPlay,
                        onState = { game = it },
                        onJump = { go(it) },
                        onMenu = { screen = Screen.Menu },
                        onToast = { toast = it },
                        fontFamily = packFont,
                    )
                }

                Screen.Menu -> ControlCenter(
                    hasGame = game != null,
                    isAuto = autoPlay,
                    isFast = fastForward,
                    isBack = fastBackward,
                    onResume = { screen = Screen.Game },
                    onSave = { if (game == null) toast = "还没有进行中的游戏" else { saveMode = "save"; screen = Screen.Save } },
                    onLoad = { saveMode = "load"; screen = Screen.Save },
                    onQuickSave = { quickSave() },
                    onQuickLoad = { quickLoad() },
                    onHome = { screen = Screen.Entry },
                    onSettings = { screen = Screen.Settings },
                    onStory = { screen = Screen.Story },
                    onAuto = {
                        autoPlay = !autoPlay
                        if (autoPlay) { fastForward = false; fastBackward = false }
                    },
                    onFastForward = {
                        fastForward = !fastForward
                        if (fastForward) { autoPlay = false; fastBackward = false }
                    },
                    onFastBackward = {
                        fastBackward = !fastBackward
                        if (fastBackward) { autoPlay = false; fastForward = false }
                    },
                    onClose = { screen = Screen.Game },
                )

                Screen.CG -> CgScreen(
                    pack = p, images = images, index = cgIndex,
                    onIndex = { cgIndex = it },
                    onExit = { screen = if (game != null) Screen.Game else Screen.Entry },
                )

                Screen.Save -> SaveScreen(
                    pack = p, images = images, saves = saves, mode = saveMode, game = game,
                    onSave = { slot -> 
                        val g = game
                        if (g == null) toast = "还没有进行中的游戏" else {
                            val node = p.nodes[g.nodeId]
                            saves.save(SaveSlot(slot, System.currentTimeMillis(), g.nodeId, node?.title ?: g.nodeId, g.lineIndex, node?.bg?.let { p.backgrounds[it]?.image }))
                            toast = "已保存到槽 ${slot + 1}"
                        }
                    },
                    onLoad = { s ->
                        if (s.exists) {
                            game = GameState(s.nodeId, s.lineIndex)
                            saves.markRead(s.nodeId)
                            screen = Screen.Game
                            toast = "已读取槽 ${s.index + 1}"
                        }
                    },
                    onBack = { screen = if (game != null) Screen.Menu else Screen.Entry },
                    onToast = { toast = it },
                )

                Screen.Story -> StoryScreen(
                    pack = p, saves = saves,
                    onJump = { id -> go(id) },
                    onBack = { screen = if (game != null) Screen.Menu else Screen.Entry },
                )

                Screen.Settings -> SettingsScreen(
                    settings = settings,
                    onChange = { s -> settings = s; settingsStore.save(s) },
                    onBack = { screen = if (game != null) Screen.Menu else Screen.Entry },
                )

                Screen.More -> MoreScreen(
                    onCg = { cgIndex = 0; screen = Screen.CG },
                    onStory = { screen = Screen.Story },
                    onSettings = { screen = Screen.Settings },
                    onBack = { screen = Screen.Entry },
                )
            }
            ToastOverlay(toast)
        }
    }
}

@Composable
private fun EntryScreen(pack: ResourcePack, images: ImageStore, onAction: (String) -> Unit) {
    Box(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        AssetImage(
            path = "images/ui/title_bg.jpg",
            store = images,
            modifier = Modifier.fillMaxWidth().fillMaxHeight(0.24f).align(Alignment.TopCenter),
            contentScale = ContentScale.Crop,
        )
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(horizontal = 16.dp)
                .padding(top = 54.dp, bottom = 14.dp)
                .verticalScroll(rememberScrollState()),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Text(pack.title, color = MaterialTheme.colorScheme.onBackground, fontSize = 17.sp, fontWeight = FontWeight.Bold, textAlign = TextAlign.Center, maxLines = 1)
            if (pack.subtitle.isNotBlank()) {
                Text(pack.subtitle, color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 9.sp, textAlign = TextAlign.Center, modifier = Modifier.padding(top = 1.dp, bottom = 6.dp))
            }
            pack.entryButtons.chunked(2).forEach { row ->
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    row.forEach { b ->
                        AppButton(
                            label = b.label,
                            icon = b.icon,
                            onClick = { onAction(b.action) },
                            accent = b.action == "start",
                            modifier = Modifier.weight(1f),
                        )
                    }
                    if (row.size == 1) Spacer(Modifier.weight(1f))
                }
                Spacer(Modifier.height(5.dp))
            }
        }
    }
}

@Composable
private fun ControlCenter(
    hasGame: Boolean,
    isAuto: Boolean,
    isFast: Boolean,
    isBack: Boolean,
    onResume: () -> Unit,
    onSave: () -> Unit,
    onLoad: () -> Unit,
    onQuickSave: () -> Unit,
    onQuickLoad: () -> Unit,
    onHome: () -> Unit,
    onSettings: () -> Unit,
    onStory: () -> Unit,
    onAuto: () -> Unit,
    onFastForward: () -> Unit,
    onFastBackward: () -> Unit,
    onClose: () -> Unit,
) {
    Box(
        Modifier.fillMaxSize().background(Color.White.copy(alpha = 0.88f)),
        contentAlignment = Alignment.Center,
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 22.dp)
                .padding(top = 22.dp, bottom = 12.dp)
                .verticalScroll(rememberScrollState()),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            Text("控制中心", color = Color(0xFF232525), fontSize = 18.sp, fontWeight = FontWeight.Bold)
            MenuRow("返回游戏", onResume, true)
            MenuRow("保存", onSave, hasGame)
            MenuRow("加载", onLoad, true)
            MenuRow("快速存档", onQuickSave, hasGame)
            MenuRow("快速读档", onQuickLoad, true)
            MenuRow("返回主页", onHome, true)
            MenuRow("设置", onSettings, true)
            MenuRow("流程图", onStory, true)
            MenuRow(if (isAuto) "停止自动播放" else "自动播放", onAuto, true)
            MenuRow(if (isFast) "停止快进" else "快进", onFastForward, true)
            MenuRow(if (isBack) "停止快退" else "快退", onFastBackward, true)
            MenuRow("收起菜单", onClose, true)
        }
    }
}

@Composable
private fun MenuRow(label: String, onClick: () -> Unit, enabled: Boolean) {
    Surface(
        color = if (enabled) Color(0xFFFAE9BB).copy(alpha = 0.72f) else Color(0xFFE8E2D6),
        shape = RoundedCornerShape(10.dp),
        modifier = Modifier.fillMaxWidth(0.88f).heightIn(min = 40.dp)
            .then(if (enabled) Modifier.clickableCompat(onClick) else Modifier),
    ) {
        Box(contentAlignment = Alignment.Center, modifier = Modifier.padding(horizontal = 8.dp, vertical = 8.dp)) {
            Text(label, color = if (enabled) Color(0xFF232525) else Color(0xFF888888), fontSize = 14.sp, fontWeight = FontWeight.Bold, maxLines = 1)
        }
    }
}

private fun Modifier.clickableCompat(onClick: () -> Unit): Modifier = this.clickable(onClick = onClick)

@Composable
private fun MoreScreen(onCg: () -> Unit, onStory: () -> Unit, onSettings: () -> Unit, onBack: () -> Unit) {
    ScreenFrame("更多", onBack) { modifier ->
        Column(
            modifier.verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            AppButton("CG 鉴赏", onCg)
            AppButton("剧情树 / 流程图", onStory)
            AppButton("设置", onSettings)
            Text("千恋＊万花 · 小米手环移植版", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 11.sp, modifier = Modifier.padding(top = 8.dp))
            Text("Android 小屏移植 demo · 资源包驱动", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 10.sp)
        }
    }
}

@Composable
private fun StoryScreen(pack: ResourcePack, saves: SaveStore, onJump: (String) -> Unit, onBack: () -> Unit) {
    val read = remember { saves.readNodes() }
    val routes = pack.routes
    var selectedRouteId by remember(routes) {
        mutableStateOf(routes.firstOrNull { it.id == "common" }?.id ?: routes.firstOrNull()?.id ?: "all")
    }
    val selected = routes.firstOrNull { it.id == selectedRouteId }
    val displayNodes = if (selected != null) {
        selected.nodeIds.mapNotNull { pack.nodes[it] }.distinctBy { it.id }
    } else {
        pack.nodes.values.toList()
    }

    ScreenFrame("剧情树", onBack) { modifier ->
        Column(modifier) {
            if (routes.isNotEmpty()) {
                Text(
                    "共通线 → 角色线",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    fontSize = 10.sp,
                    modifier = Modifier.padding(bottom = 4.dp),
                )
                Row(
                    modifier = Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                    horizontalArrangement = Arrangement.spacedBy(6.dp),
                ) {
                    routes.forEach { route ->
                        val active = route.id == selectedRouteId
                        Surface(
                            color = if (active) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.surfaceVariant,
                            shape = RoundedCornerShape(20.dp),
                            modifier = Modifier.then(Modifier.clickableCompat { selectedRouteId = route.id }),
                        ) {
                            Text(
                                route.label,
                                color = if (active) MaterialTheme.colorScheme.onPrimary else MaterialTheme.colorScheme.onSurface,
                                fontSize = 11.sp,
                                fontWeight = if (active) FontWeight.Bold else FontWeight.Normal,
                                maxLines = 1,
                                modifier = Modifier.padding(horizontal = 11.dp, vertical = 6.dp),
                            )
                        }
                    }
                }
                if (selected != null) {
                    Text(
                        "${selected.label} · ${selected.startPage}–${selected.endPage} 页 · ${displayNodes.size} 段" +
                            if (selected.cgPrefix.isNotBlank()) " · CG ${selected.cgPrefix}" else "",
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        fontSize = 10.sp,
                        modifier = Modifier.padding(top = 6.dp, bottom = 4.dp),
                    )
                }
            }
            LazyColumn(
                modifier = Modifier.weight(1f),
                verticalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                items(displayNodes, key = { it.id }) { node ->
                    val isRead = read.contains(node.id)
                    Surface(
                        color = MaterialTheme.colorScheme.surface,
                        shape = RoundedCornerShape(12.dp),
                        modifier = Modifier.fillMaxWidth().heightIn(min = 52.dp)
                            .then(Modifier.clickableCompat { onJump(node.id) }),
                    ) {
                        Column(Modifier.padding(horizontal = 12.dp, vertical = 8.dp)) {
                            Text(node.title, color = MaterialTheme.colorScheme.onSurface, fontSize = 13.sp, fontWeight = FontWeight.SemiBold, maxLines = 1)
                            Text("${node.id} · ${node.lineCount} 句 · ${if (isRead) "已读" else "未读"}", color = if (isRead) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 10.sp)
                        }
                    }
                }
            }
        }
    }
}
