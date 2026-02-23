import { useCallback, useEffect, useState, useRef } from "react";
import { invoke } from "@tauri-apps/api/core";
import { getCurrentWindow } from "@tauri-apps/api/window";
import { open } from "@tauri-apps/plugin-shell";
import { open as openDialog } from "@tauri-apps/plugin-dialog";
import {
  Box,
  Button,
  CircularProgress,
  Alert,
  TextField,
  Typography,
  Paper,
  Stack,
  Divider,
  IconButton,
  Tooltip,
} from "@mui/material";
import {
  Settings,
  GitHub,
  Email,
  OpenInNew,
  Remove,
  CropSquare,
  Close,
} from "@mui/icons-material";

interface ModelStatus {
  model_dir: string;
  ready: boolean;
  missing: string[];
  total_required: number;
}

type Platform = "macos" | "windows" | "linux";

function App() {
  const win = getCurrentWindow();
  const [platform, setPlatform] = useState<Platform>("windows");
  const [status, setStatus] = useState<ModelStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [refAudioPath, setRefAudioPath] = useState<string>("");
  const [refText, setRefText] = useState("这是克隆音色参考音频，很高兴在这再次与你相见");
  const [targetText, setTargetText] = useState("你好，欢迎使用 MuseSynther 语音合成测试。");
  const [synthesizing, setSynthesizing] = useState(false);
  const [lastWavBase64, setLastWavBase64] = useState<string | null>(null);

  const lastClickTimeRef = useRef<number>(0);
  const isDraggingRef = useRef<boolean>(false);

  const clearDragPending = useCallback(() => {}, []);

  useEffect(() => {
    const p = navigator.platform.toLowerCase();
    const ua = navigator.userAgent.toLowerCase();
    if (p.includes("mac") || ua.includes("mac")) setPlatform("macos");
    else if (p.includes("win") || ua.includes("win")) setPlatform("windows");
    else setPlatform("linux");
  }, []);

  const handleTitleBarMouseDown = useCallback(
    (e: React.MouseEvent) => {
      if (e.button !== 0) return;
      const now = Date.now();
      if (now - lastClickTimeRef.current < 300) {
        clearDragPending();
        return;
      }
      lastClickTimeRef.current = now;
      try {
        win.startDragging();
      } catch (_) {}
    },
    [win, clearDragPending]
  );

  const handleTitleBarDoubleClick = useCallback(
    async (e: React.MouseEvent) => {
      e.preventDefault();
      e.stopPropagation();
      clearDragPending();
      isDraggingRef.current = true;
      try {
        await win.toggleMaximize();
      } catch (_) {}
      setTimeout(() => {
        isDraggingRef.current = false;
      }, 100);
    },
    [win, clearDragPending]
  );

  const checkModels = useCallback(async () => {
    setError(null);
    try {
      const result = await invoke<ModelStatus>("check_models_command");
      setStatus(result);
    } catch (e) {
      setError(String(e));
      setStatus(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    checkModels();
  }, [checkModels]);

  const handleDownload = async () => {
    setDownloading(true);
    setError(null);
    try {
      await invoke("download_models_command");
      await checkModels();
    } catch (e) {
      setError(String(e));
    } finally {
      setDownloading(false);
    }
  };

  const handleSelectRefAudio = async () => {
    try {
      const selected = await openDialog({
        multiple: false,
        filters: [{ name: "WAV", extensions: ["wav"] }],
      });
      if (selected && typeof selected === "string") {
        setRefAudioPath(selected);
      }
    } catch (e) {
      setError(String(e));
    }
  };

  const handleSynthesize = async () => {
    if (!refAudioPath.trim()) {
      setError("请先选择参考音频（WAV 文件）");
      return;
    }
    setSynthesizing(true);
    setError(null);
    setLastWavBase64(null);
    try {
      const base64 = await invoke<string>("synthesize_command", {
        text: targetText,
        refAudioPath,
        refText,
      });
      setLastWavBase64(base64);
    } catch (e) {
      setError(String(e));
    } finally {
      setSynthesizing(false);
    }
  };

  const wavDataUrl = lastWavBase64
    ? `data:audio/wav;base64,${lastWavBase64}`
    : null;

  const headerSx = {
    sticky: true,
    top: 0,
    zIndex: 50,
    flexShrink: 0,
    height: 40,
    display: "flex",
    alignItems: "center",
    borderBottom: "1px solid #6B7280",
    bgcolor: "rgba(26, 29, 35, 0.92)",
    backdropFilter: "blur(12px)",
    WebkitBackdropFilter: "blur(12px)",
    userSelect: "none" as const,
    pl: platform === "macos" ? "64px" : 0,
  };

  const noDragSx = {
    WebkitAppRegion: "no-drag" as const,
    appRegion: "no-drag" as const,
  };

  return (
    <Box
      sx={{
        minHeight: "100vh",
        display: "flex",
        flexDirection: "column",
        overflow: "hidden",
        bgcolor: "transparent",
        color: "#E8E8E8",
      }}
    >
      {/* 菜单栏：整栏可拖拽，按钮区域 no-drag */}
      <Box component="header" sx={headerSx} data-tauri-drag-region>
        {/* macOS 窗口控制按钮 */}
        {platform === "macos" && (
          <Box
            sx={{
              position: "absolute",
              left: 8,
              top: "50%",
              transform: "translateY(-50%)",
              display: "flex",
              gap: 0.5,
              alignItems: "center",
              zIndex: 1000,
              ...noDragSx,
            }}
          >
            <Box
              component="button"
              onClick={() => win.close()}
              sx={{
                width: 12,
                height: 12,
                borderRadius: "50%",
                bgcolor: "#ff5f57",
                border: "none",
                cursor: "pointer",
                "&:hover": { bgcolor: "#ff3b30" },
              }}
              title="关闭"
            />
            <Box
              component="button"
              onClick={() => win.minimize()}
              sx={{
                width: 12,
                height: 12,
                borderRadius: "50%",
                bgcolor: "#ffbd2e",
                border: "none",
                cursor: "pointer",
                "&:hover": { bgcolor: "#ff9500" },
              }}
              title="最小化"
            />
            <Box
              component="button"
              onClick={() => win.toggleMaximize()}
              sx={{
                width: 12,
                height: 12,
                borderRadius: "50%",
                bgcolor: "#28c840",
                border: "none",
                cursor: "pointer",
                "&:hover": { bgcolor: "#1fb82e" },
              }}
              title="全屏"
            />
          </Box>
        )}

        {/* 左侧：应用名（可拖拽，双击放大） */}
        <Box
          data-tauri-drag-region
          onMouseDown={handleTitleBarMouseDown}
          onDoubleClick={handleTitleBarDoubleClick}
          sx={{
            display: "flex",
            alignItems: "center",
            px: 2,
            height: "100%",
            cursor: "default",
            flex: "0 0 auto",
            gap: 1,
          }}
        >
          {platform !== "macos" && (
            <Box
              component="img"
              src="/icon.png"
              alt=""
              sx={{ width: 24, height: 24, borderRadius: 0.5 }}
              onError={(e: React.SyntheticEvent<HTMLImageElement>) => {
                e.currentTarget.style.display = "none";
              }}
            />
          )}
          <Typography variant="body2" fontWeight={600} color="#E8E8E8" sx={{ mr: platform === "macos" ? 0 : 2 }}>
            缪斯合成器
          </Typography>
        </Box>

        {/* 中间：标题占位（可拖拽，双击放大） */}
        <Box
          data-tauri-drag-region
          onMouseDown={handleTitleBarMouseDown}
          onDoubleClick={handleTitleBarDoubleClick}
          sx={{
            flex: 1,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            height: "100%",
            cursor: "default",
          }}
        >
          <Typography variant="caption" color="#9CA3AF">
            语音合成测试
          </Typography>
        </Box>

        {/* 右侧：链接与设置 */}
        <Box sx={{ display: "flex", alignItems: "center", height: "100%", px: 0.5, gap: 0, borderRight: "1px solid #6B7280", mr: 0.5, ...noDragSx }}>
          <Tooltip title="GitHub 仓库" arrow>
            <IconButton
              size="small"
              onClick={() => open("https://github.com/LSTM-Kirigaya/MuseSynther")}
              sx={{
                width: 24,
                height: 24,
                color: "#9CA3AF",
                "&:hover": { bgcolor: "rgba(255,255,255,0.08)", color: "#E8E8E8" },
              }}
            >
              <GitHub sx={{ fontSize: 14 }} />
            </IconButton>
          </Tooltip>
          <Tooltip title="联系邮箱 zhelonghuang@qq.com" arrow>
            <IconButton
              size="small"
              onClick={() => open("mailto:zhelonghuang@qq.com")}
              sx={{
                width: 24,
                height: 24,
                color: "#9CA3AF",
                "&:hover": { bgcolor: "rgba(255,255,255,0.08)", color: "#E8E8E8" },
              }}
            >
              <Email sx={{ fontSize: 14 }} />
            </IconButton>
          </Tooltip>
          <Tooltip title="个人网站" arrow>
            <IconButton
              size="small"
              onClick={() => open("https://kirigaya.cn/about")}
              sx={{
                width: 24,
                height: 24,
                color: "#9CA3AF",
                "&:hover": { bgcolor: "rgba(255,255,255,0.08)", color: "#E8E8E8" },
              }}
            >
              <OpenInNew sx={{ fontSize: 14 }} />
            </IconButton>
          </Tooltip>
        </Box>

        <Box sx={{ display: "flex", alignItems: "center", height: "100%", px: 0.5, gap: 0.25, ...noDragSx }}>
          <Tooltip title="设置" arrow>
            <IconButton
              size="small"
              sx={{
                width: 28,
                height: 28,
                color: "#9CA3AF",
                "&:hover": { bgcolor: "rgba(255,255,255,0.08)", color: "#E8E8E8" },
              }}
            >
              <Settings sx={{ fontSize: 16 }} />
            </IconButton>
          </Tooltip>
        </Box>

        {/* Windows/Linux 窗口控制：最小化 / 最大化 / 关闭 */}
        {platform !== "macos" && (
          <Box sx={{ display: "flex", alignItems: "center", borderLeft: "1px solid #6B7280", ...noDragSx }}>
            <Tooltip title="最小化" arrow>
              <IconButton
                size="small"
                onClick={(e) => {
                  e.stopPropagation();
                  win.minimize();
                }}
                sx={{
                  width: 40,
                  height: 40,
                  borderRadius: 0,
                  color: "#9CA3AF",
                  "&:hover": { bgcolor: "rgba(255,255,255,0.08)", color: "#E8E8E8" },
                }}
              >
                <Remove sx={{ fontSize: 16 }} />
              </IconButton>
            </Tooltip>
            <Tooltip title="最大化" arrow>
              <IconButton
                size="small"
                onClick={(e) => {
                  e.stopPropagation();
                  win.toggleMaximize();
                }}
                sx={{
                  width: 40,
                  height: 40,
                  borderRadius: 0,
                  color: "#9CA3AF",
                  "&:hover": { bgcolor: "rgba(255,255,255,0.08)", color: "#E8E8E8" },
                }}
              >
                <CropSquare sx={{ fontSize: 16 }} />
              </IconButton>
            </Tooltip>
            <Tooltip title="关闭" arrow>
              <IconButton
                size="small"
                onClick={(e) => {
                  e.stopPropagation();
                  win.close();
                }}
                sx={{
                  width: 40,
                  height: 40,
                  borderRadius: 0,
                  color: "#9CA3AF",
                  "&:hover": { bgcolor: "#e53935", color: "#fff" },
                }}
              >
                <Close sx={{ fontSize: 16 }} />
              </IconButton>
            </Tooltip>
          </Box>
        )}
      </Box>

      {/* 主内容区 */}
      <Box sx={{ flex: 1, overflow: "auto", p: 3, bgcolor: "rgba(26, 29, 35, 0.72)" }}>
        {loading ? (
          <Box sx={{ display: "flex", alignItems: "center", justifyContent: "center", minHeight: 200 }}>
            <CircularProgress sx={{ color: "#00E5CC" }} />
          </Box>
        ) : (
          <>
            <Typography variant="h5" sx={{ mb: 2, color: "#00E5CC" }}>
              MuseSynther · 语音合成测试
            </Typography>

            {error && (
              <Alert severity="error" onClose={() => setError(null)} sx={{ mb: 2 }}>
                {error}
              </Alert>
            )}

            <Paper
              elevation={0}
              sx={{
                p: 2,
                mb: 2,
                bgcolor: "rgba(26, 29, 35, 0.9)",
                border: "1px solid #6B7280",
                borderRadius: 1,
              }}
            >
              <Typography variant="subtitle2" color="#9CA3AF" gutterBottom>
                模型状态
              </Typography>
              {status?.ready ? (
                <Typography color="#69F0AE">已就绪 · {status.model_dir}</Typography>
              ) : (
                <Stack direction="row" alignItems="center" spacing={2}>
                  <Typography color="#FFAB40">
                    缺少 {status?.missing?.length ?? 0} 个文件，请下载权重
                  </Typography>
                  <Button
                    variant="contained"
                    size="small"
                    disabled={downloading}
                    onClick={handleDownload}
                    sx={{
                      bgcolor: "#00E5CC",
                      color: "#1A1D23",
                      "&:hover": { bgcolor: "#00B8A3" },
                    }}
                  >
                    {downloading ? <CircularProgress size={20} color="inherit" /> : "自动下载"}
                  </Button>
                </Stack>
              )}
            </Paper>

            <Paper
              elevation={0}
              sx={{
                p: 2,
                bgcolor: "rgba(26, 29, 35, 0.9)",
                border: "1px solid #6B7280",
                borderRadius: 1,
              }}
            >
              <Typography variant="subtitle2" color="#00E5CC" gutterBottom>
                快速测试合成
              </Typography>
              <Stack spacing={2}>
                <Button
                  variant="outlined"
                  size="small"
                  onClick={handleSelectRefAudio}
                  sx={{ borderColor: "#6B7280", color: "#E8E8E8", alignSelf: "flex-start" }}
                >
                  选择参考音频 (WAV)
                </Button>
                {refAudioPath && (
                  <Typography variant="caption" color="#9CA3AF">
                    已选: {refAudioPath}
                  </Typography>
                )}
                <TextField
                  label="参考音频对应的文字"
                  value={refText}
                  onChange={(e) => setRefText(e.target.value)}
                  fullWidth
                  multiline
                  minRows={1}
                  size="small"
                  sx={{
                    "& .MuiOutlinedInput-root": {
                      color: "#E8E8E8",
                      "& fieldset": { borderColor: "#6B7280" },
                    },
                    "& .MuiInputLabel-root": { color: "#9CA3AF" },
                  }}
                />
                <TextField
                  label="要合成的目标文字"
                  value={targetText}
                  onChange={(e) => setTargetText(e.target.value)}
                  fullWidth
                  multiline
                  minRows={2}
                  size="small"
                  sx={{
                    "& .MuiOutlinedInput-root": {
                      color: "#E8E8E8",
                      "& fieldset": { borderColor: "#6B7280" },
                    },
                    "& .MuiInputLabel-root": { color: "#9CA3AF" },
                  }}
                />
                <Button
                  variant="contained"
                  disabled={!status?.ready || synthesizing}
                  onClick={handleSynthesize}
                  sx={{
                    bgcolor: "#C678DD",
                    color: "#fff",
                    "&:hover": { bgcolor: "#E040FB" },
                  }}
                >
                  {synthesizing ? (
                    <>
                      <CircularProgress size={20} sx={{ color: "#fff", mr: 1 }} />
                      合成中…
                    </>
                  ) : (
                    "合成试听"
                  )}
                </Button>
                {wavDataUrl && (
                  <>
                    <Divider sx={{ borderColor: "#6B7280" }} />
                    <Typography variant="caption" color="#69F0AE">
                      试听
                    </Typography>
                    <audio controls src={wavDataUrl} style={{ width: "100%", maxWidth: 400 }} />
                  </>
                )}
              </Stack>
            </Paper>
          </>
        )}
      </Box>
    </Box>
  );
}

export default App;
