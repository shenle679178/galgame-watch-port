package com.dsh.galgame

import android.util.Log
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Shadow
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.withContext

// 现场排查用：游戏画面右上角叠加 node/line/媒体 id，测完改回 false
private const val DBG_OVERLAY = false

@Composable
fun GameScreen(
    pack: ResourcePack,
    images: ImageStore,
    scriptStore: ScriptStore,
    saves: SaveStore,
    settings: GameSettings,
    state: GameState,
    fastForward: Boolean,
    fastBackward: Boolean,
    autoPlay: Boolean,
    onState: (GameState) -> Unit,
    onJump: (String) -> Unit,
    onMenu: () -> Unit,
    onToast: (String) -> Unit,
    fontFamily: FontFamily? = null,
) {
    val node = pack.nodes[state.nodeId] ?: pack.nodes[pack.startNode] ?: return
    var loaded by remember(node.id) {
        mutableStateOf(if (node.lines.isNotEmpty()) node.lines else null)
    }
    LaunchedEffect(node.id) {
        if (loaded == null) loaded = scriptStore.lines(node.id)
    }
    val lines = loaded
    if (lines == null) {
        LoadingGame(pack, images, node)
        return
    }

    val lineIndex = state.lineIndex.coerceIn(0, maxOf(0, lines.lastIndex))
    val line = lines.getOrNull(lineIndex) ?: StoryLine(text = "（该节点没有台词）")
    // 背景继承：不少移植包的 line.bg 只在少数行声明，其余为空 —— 空就沿用上一张，
    // 否则大量台词掉到纯黑（读起来像黑屏小说）。跨节点也延续，避免分块处突然黑屏。
    var lastBg by remember { mutableStateOf<String?>(null) }
    LaunchedEffect(node.id) {
        node.bg?.takeIf { pack.backgrounds.containsKey(it) }?.let { lastBg = it }
    }
    LaunchedEffect(line.bg) {
        val b = line.bg
        if (!b.isNullOrBlank() && pack.backgrounds.containsKey(b)) lastBg = b
    }
    val bgId = line.bg?.takeIf { pack.backgrounds.containsKey(it) } ?: lastBg
    val bg = bgId?.let { pack.backgrounds[it] }
    val cg = line.cg?.let { pack.cgMap[it] }
    // CG 图缺失时回退到背景层，避免整屏黑掉（断链数据防御）
    var cgOk by remember(cg?.image) { mutableStateOf(cg != null) }
    LaunchedEffect(cg?.image) {
        cgOk = if (cg == null) false else withContext(Dispatchers.IO) { images.load(cg.image) != null }
    }
    val chara = if (cg == null || !cgOk) line.chara?.let { pack.characters[it] } else null
    LaunchedEffect(node.id, lineIndex) {
        Log.e(
            "GALGAME",
            "node=${node.id} line=$lineIndex sp=${line.speaker} " +
                "bg=${line.bg ?: "-"}/${bgId ?: "-"} chara=${line.chara ?: "-"} cg=${line.cg ?: "-"} cgOk=$cgOk"
        )
    }
    var showChoices by remember(node.id, lineIndex) { mutableStateOf(false) }

    BoxWithConstraints(Modifier.fillMaxSize()) {
        val density = LocalDensity.current
        val textSp = (settings.fontSize * 0.72f).coerceIn(15f, 22f)
        val textMaxWidth = (with(density) { maxWidth.toPx() } - with(density) { 52.dp.toPx() }).toInt()
        val textMaxHeight = with(density) { 72.dp.toPx() }.toInt()
        val unread = colorOf(settings.unreadColor, Color.White)
        val read = colorOf(settings.readColor, Color(0xFFD495D4))
        val textStyle = TextStyle(
            color = unread,
            fontSize = textSp.sp,
            lineHeight = (textSp * 1.3f).sp,
            fontWeight = if (settings.boldText) FontWeight.Bold else FontWeight.Normal,
            shadow = Shadow(color = Color.Black, offset = Offset(0f, 1f), blurRadius = 6f),
            fontFamily = fontFamily,
        )
        val measurer = rememberTextMeasurer()
        val pages = remember(line.text, textMaxWidth, textMaxHeight, textSp) {
            paginateText(line.text, textStyle, measurer, textMaxWidth, textMaxHeight)
        }
        val page = state.page.coerceIn(0, pages.lastIndex)
        val fullPage = pages.getOrElse(page) { "" }
        val readKey = "${node.id}:$lineIndex:$page"
        var typed by remember(node.id, lineIndex, page) { mutableIntStateOf(0) }
        var pageRead by remember(readKey) { mutableStateOf(saves.isPageRead(readKey)) }
        val atLastLine = lineIndex >= lines.lastIndex
        val choiceReady = atLastLine && page >= pages.lastIndex && node.choices.isNotEmpty()

        LaunchedEffect(node.id, lineIndex, page, fullPage, settings.textSpeed) {
            if (settings.textSpeed <= 0 || fullPage.isEmpty()) {
                typed = fullPage.length
            } else {
                typed = 0
                for (i in 1..fullPage.length) {
                    // 至少 30fps，避免 15ms/字把 UI 线程推到 60fps 以上。
                    delay(maxOf(settings.textSpeed, 33).toLong())
                    typed = i
                }
            }
        }
        LaunchedEffect(typed, fullPage, readKey) {
            if (fullPage.isNotEmpty() && typed >= fullPage.length && !pageRead) {
                saves.markPageRead(readKey)
                // 保持本页首次显示为未读色；下次进入该页时 pageRead 才为 true。
            }
        }

        fun advance() {
            if (state.cleared) {
                onState(state.copy(cleared = false))
                return
            }
            if (typed < fullPage.length) {
                typed = fullPage.length
                return
            }
            if (page < pages.lastIndex) {
                onState(state.copy(page = page + 1))
                return
            }
            if (lineIndex < lines.lastIndex) {
                onState(GameState(node.id, lineIndex + 1, 0, false))
                return
            }
            if (node.choices.isNotEmpty()) {
                showChoices = true
                return
            }
            if (node.next != null) onJump(node.next!!) else onToast("已到剧情结尾")
        }

        fun back() {
            if (state.cleared) {
                onState(state.copy(cleared = false))
                return
            }
            if (page > 0) onState(state.copy(page = page - 1))
            else if (lineIndex > 0) onState(GameState(node.id, lineIndex - 1, 0, false))
        }

        fun performGesture(action: String) {
            when (action) {
                "nextPage", "nextLine" -> if (choiceReady) showChoices = true else advance()
                "prevPage", "prevLine" -> back()
                "clearText" -> onState(state.copy(cleared = true))
                "menu" -> onMenu()
                "none" -> Unit
                else -> onToast("未配置的手势动作：$action")
            }
        }

        if (cg != null && cgOk) {
            AssetImage(cg.image, images, Modifier.fillMaxSize(), ContentScale.Crop)
        } else {
            if (bg != null) {
                AssetImage(bg.image, images, Modifier.fillMaxSize(), ContentScale.Crop)
            } else {
                Box(Modifier.fillMaxSize().background(Color(0xFF070B14)))
            }
            if (chara != null) {
                val z = line.scale
                val s = when (z) { 1 -> 0.7f; 2 -> 1.3f; else -> 1f }
                val tx = with(density) { (if (z == 1) 10.dp else if (z == 2) (-15).dp else 0.dp).toPx() }
                val ty = with(density) { (if (z == 1) 20.dp else if (z == 2) 10.dp else 20.dp).toPx() }
                AssetImage(
                    path = chara.image,
                    store = images,
                    modifier = Modifier
                        .align(Alignment.BottomCenter)
                        .fillMaxHeight(1.02f)
                        .fillMaxWidth(0.86f)
                        .graphicsLayer {
                            scaleX = s; scaleY = s
                            translationX = tx; translationY = ty
                        },
                    contentScale = ContentScale.Fit,
                )
            }
        }

        Box(
            Modifier
                .fillMaxSize()
                .background(Color.Black.copy(alpha = settings.dimLevel / 100f))
                .pointerInput(node.id, lineIndex, page, pages.size, state.cleared, choiceReady) {
                    detectGalgameGestures(
                        onTap = { performGesture(pack.gestures.tap) },
                        onLongPress = { performGesture(pack.gestures.longPress) },
                        onSwipeLeft = { performGesture(pack.gestures.swipeLeft) },
                        onSwipeRight = { performGesture(pack.gestures.swipeRight) },
                        onSwipeVertical = { up -> performGesture(if (up) pack.gestures.swipeUp else pack.gestures.swipeDown) },
                    )
                },
        )

        // 左上角静默热区：不靠滑动手势也能叫出控制中心（存档/快存/设置）
        Box(
            Modifier
                .align(Alignment.TopStart)
                .size(36.dp)
                .clickable(
                    interactionSource = remember { MutableInteractionSource() },
                    indication = null,
                ) { onMenu() },
        )

        if (!state.cleared) {
            // 底部渐变底板：不依赖 images/ui/board.png（多数移植包没有这张图，
            // 之前白字直接压在浅色背景上糊成一片），纯 Compose 绘制
            Box(
                Modifier
                    .fillMaxSize()
                    .background(
                        Brush.verticalGradient(
                            colorStops = arrayOf(
                                0.00f to Color.Transparent,
                                0.48f to Color.Transparent,
                                0.66f to Color.Black.copy(alpha = 0.42f),
                                0.82f to Color.Black.copy(alpha = 0.70f),
                                1.00f to Color.Black.copy(alpha = 0.88f),
                            )
                        )
                    ),
            )
            AssetImage(
                path = "images/ui/board.png",
                store = images,
                modifier = Modifier.fillMaxSize(),
                contentScale = ContentScale.FillBounds,
            )
            Column(
                modifier = Modifier
                    .align(Alignment.BottomStart)
                    .fillMaxWidth()
                    .padding(start = 26.dp, end = 26.dp, bottom = 44.dp),
            ) {
                if (line.speaker.isNotBlank()) {
                    Text(
                        text = line.speaker,
                        color = if (pageRead) read else unread,
                        fontSize = (textSp + 1f).sp,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                        style = TextStyle(shadow = Shadow(Color.Black, Offset(0f, 1f), 6f),
                                          fontFamily = fontFamily),
                    )
                    Spacer(Modifier.height(2.dp))
                }
                Text(
                    text = if (fullPage.isEmpty()) "" else fullPage.take(typed),
                    style = textStyle.copy(color = if (pageRead) read else unread),
                    maxLines = 3,
                    overflow = TextOverflow.Clip,
                )
            }
        }

        if (choiceReady && (showChoices || atLastLine)) {
            Column(
                modifier = Modifier
                    .align(Alignment.Center)
                    .fillMaxWidth(0.88f)
                    .background(Color.Black.copy(alpha = 0.68f), RoundedCornerShape(12.dp))
                    .padding(10.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(7.dp),
            ) {
                Text("选择", color = Color.White, fontSize = 14.sp, textAlign = TextAlign.Center)
                node.choices.forEach { c ->
                    AppButton(label = c.text, onClick = { onJump(c.next) }, modifier = Modifier.fillMaxWidth())
                }
            }
        }

        if (DBG_OVERLAY) {
            Text(
                text = "${node.id}:${lineIndex}/${lines.size} g=${line.cg ?: "-"} b=${line.bg ?: "-"} c=${line.chara ?: "-"} ok=$cgOk",
                color = Color(0xFF7CFC00),
                fontSize = 7.sp,
                maxLines = 2,
                modifier = Modifier
                    .align(Alignment.TopEnd)
                    .fillMaxWidth()
                    .padding(start = 46.dp, top = 2.dp, end = 3.dp),
                textAlign = TextAlign.End,
            )
        }

        LaunchedEffect(autoPlay, typed, fullPage, choiceReady, settings.autoPlayDelay) {
            if (autoPlay && !choiceReady && typed >= fullPage.length && fullPage.isNotEmpty()) {
                delay(settings.autoPlayDelay.toLong())
                advance()
            }
        }
        LaunchedEffect(fastForward, choiceReady, node.id, lineIndex, page, typed) {
            if (fastForward && !choiceReady && lines.isNotEmpty()) {
                delay(320)
                advance()
            }
        }
        LaunchedEffect(fastBackward, node.id, lineIndex, page) {
            if (fastBackward) {
                delay(360)
                back()
            }
        }
    }
}

@Composable
private fun LoadingGame(pack: ResourcePack, images: ImageStore, node: StoryNode) {
    Box(Modifier.fillMaxSize().background(Color(0xFF070B14))) {
        node.bg?.let { pack.backgrounds[it] }?.let {
            AssetImage(it.image, images, Modifier.fillMaxSize(), ContentScale.Crop)
        }
        Box(Modifier.fillMaxSize().background(Color.Black.copy(alpha = 0.35f)))
        Column(Modifier.align(Alignment.Center), horizontalAlignment = Alignment.CenterHorizontally) {
            CircularProgressIndicator(color = Color(0xFFD495D4))
            Spacer(Modifier.height(8.dp))
            Text("加载 ${node.title}…", color = Color.White, fontSize = 12.sp)
        }
    }
}
