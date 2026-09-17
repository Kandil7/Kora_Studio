"""Tests for video assembly engine (kora/engines/video.py)."""

from __future__ import annotations

import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

import pytest

from kora.engines.video import VideoAssembler, VideoConfig, detect_nvenc


class TestDetectNvenc:
    @patch("kora.engines.video.subprocess.run")
    def test_nvenc_found(self, mock_run) -> None:
        mock_run.return_value = MagicMock(returncode=0, stdout="h264_nvenc ffmpeg version 6.0")
        assert detect_nvenc() is True

    @patch("kora.engines.video.subprocess.run")
    def test_nvenc_not_found(self, mock_run) -> None:
        mock_run.return_value = MagicMock(returncode=0, stdout="libx264 ffmpeg version 6.0")
        assert detect_nvenc() is False

    @patch("kora.engines.video.subprocess.run", side_effect=FileNotFoundError)
    def test_ffmpeg_not_installed(self, mock_run) -> None:
        assert detect_nvenc() is False


class TestVideoConfig:
    def test_defaults(self) -> None:
        cfg = VideoConfig()
        assert cfg.fps == 30
        assert cfg.use_gpu is False
        assert cfg.codec == "libx264"

    def test_custom(self) -> None:
        cfg = VideoConfig(fps=24, resolution=(1280, 720), crf=18, use_gpu=True)
        assert cfg.fps == 24
        assert cfg.resolution == (1280, 720)
        assert cfg.crf == 18
        assert cfg.use_gpu is True


class TestVideoAssembler:
    def test_missing_audio(self) -> None:
        asm = VideoAssembler()
        result = asm.assemble_from_audio("/tmp/nonexistent.mp3", "/tmp/out.mp4")
        assert result.success is False
        assert "not found" in result.error

    def test_resolve_codec_cpu(self) -> None:
        asm = VideoAssembler(VideoConfig(use_gpu=False))
        assert asm._resolve_codec() == "libx264"

    @patch("kora.engines.video.detect_nvenc", return_value=True)
    def test_resolve_codec_gpu_nvenc(self, mock_nvenc) -> None:
        asm = VideoAssembler(VideoConfig(use_gpu=True))
        assert asm._resolve_codec() == "h264_nvenc"

    @patch("kora.engines.video.detect_nvenc", return_value=False)
    def test_resolve_codec_gpu_fallback(self, mock_nvenc) -> None:
        asm = VideoAssembler(VideoConfig(use_gpu=True))
        assert asm._resolve_codec() == "libx264"

    def test_assemble_timeline_empty(self) -> None:
        asm = VideoAssembler()
        result = asm.assemble_timeline([], "/tmp/out.mp4")
        assert result.success is False
        assert "No audio" in result.error

    def test_build_ffmpeg_command_no_bg(self) -> None:
        with TemporaryDirectory() as tmpdir:
            audio = Path(tmpdir) / "test.mp3"
            audio.write_text("fake")
            output = Path(tmpdir) / "out.mp4"

            with patch.object(VideoAssembler, "_get_duration", return_value=5.0):
                asm = VideoAssembler(VideoConfig(resolution=(1280, 720)))
                cmd = asm._build_ffmpeg_command(str(audio), str(output))
                assert "ffmpeg" in cmd
                assert "-y" in cmd
                assert str(output) in cmd
                assert "libx264" in cmd

    def test_build_ffmpeg_command_with_existing_bg(self) -> None:
        with TemporaryDirectory() as tmpdir:
            audio = Path(tmpdir) / "test.mp3"
            audio.write_text("fake")
            bg = Path(tmpdir) / "bg.png"
            bg.write_bytes(b"\x89PNG")
            output = Path(tmpdir) / "out.mp4"

            with patch.object(VideoAssembler, "_get_duration", return_value=5.0):
                asm = VideoAssembler()
                cmd = asm._build_ffmpeg_command(str(audio), str(output), str(bg))
                assert "-loop" in cmd
                assert "-tune" in cmd
                assert "stillimage" in cmd
                assert "-shortest" in cmd

    def test_build_ffmpeg_command_with_missing_bg(self) -> None:
        with TemporaryDirectory() as tmpdir:
            audio = Path(tmpdir) / "test.mp3"
            audio.write_text("fake")
            output = Path(tmpdir) / "out.mp4"

            with patch.object(VideoAssembler, "_get_duration", return_value=5.0):
                asm = VideoAssembler()
                cmd = asm._build_ffmpeg_command(
                    str(audio), str(output), str(Path(tmpdir) / "missing.png")
                )
                assert "-f" in cmd
                assert "lavfi" in cmd
                assert any("color=c=" in arg for arg in cmd)

    def test_build_ffmpeg_command_with_subtitle_text(self) -> None:
        with TemporaryDirectory() as tmpdir:
            audio = Path(tmpdir) / "test.mp3"
            audio.write_text("fake")
            output = Path(tmpdir) / "out.mp4"

            with patch.object(VideoAssembler, "_get_duration", return_value=5.0):
                asm = VideoAssembler()
                cmd = asm._build_ffmpeg_command(
                    str(audio), str(output), subtitle_text="Hello world"
                )
                assert "ffmpeg" in cmd


class TestGetDuration:
    @patch("kora.engines.video.subprocess.run")
    def test_duration_success(self, mock_run) -> None:
        mock_run.return_value = MagicMock(returncode=0, stdout="12.345\n")
        asm = VideoAssembler()
        dur = asm._get_duration("/tmp/test.mp3")
        assert dur == pytest.approx(12.345)

    @patch("kora.engines.video.subprocess.run")
    def test_duration_empty_output(self, mock_run) -> None:
        mock_run.return_value = MagicMock(returncode=0, stdout="")
        asm = VideoAssembler()
        dur = asm._get_duration("/tmp/test.mp3")
        assert dur == 0.0

    @patch("kora.engines.video.subprocess.run", side_effect=FileNotFoundError)
    def test_duration_ffprobe_missing(self, mock_run) -> None:
        asm = VideoAssembler()
        dur = asm._get_duration("/tmp/test.mp3")
        assert dur == 0.0

    @patch(
        "kora.engines.video.subprocess.run", side_effect=subprocess.TimeoutExpired("ffprobe", 30)
    )
    def test_duration_timeout(self, mock_run) -> None:
        asm = VideoAssembler()
        dur = asm._get_duration("/tmp/test.mp3")
        assert dur == 0.0


class TestRunFFmpegSimple:
    @patch("kora.engines.video.subprocess.run")
    def test_success(self, mock_run) -> None:
        with TemporaryDirectory() as tmpdir:
            audio = Path(tmpdir) / "test.mp3"
            audio.write_bytes(b"\x00" * 100)
            output = Path(tmpdir) / "out.mp4"
            output.write_bytes(b"\x00" * 1000)

            mock_run.return_value = MagicMock(returncode=0, stdout="ok", stderr="")
            asm = VideoAssembler()
            with patch.object(asm, "_get_duration", return_value=5.0):
                result = asm._run_ffmpeg_simple(["ffmpeg", "-y"], str(audio), str(output))
                assert result.success is True
                assert result.output_path == str(output)
                assert result.duration_seconds == 5.0
                assert result.file_size_bytes == 1000
                assert result.ffmpeg_output == "ok"

    @patch("kora.engines.video.subprocess.run")
    def test_failure_nonzero_returncode(self, mock_run) -> None:
        mock_run.return_value = MagicMock(returncode=1, stdout="", stderr="error msg")
        asm = VideoAssembler()
        result = asm._run_ffmpeg_simple(["ffmpeg"], "/tmp/audio.mp3", "/tmp/out.mp4")
        assert result.success is False
        assert "code 1" in result.error
        assert "error msg" in result.ffmpeg_output

    @patch(
        "kora.engines.video.subprocess.run", side_effect=subprocess.TimeoutExpired("ffmpeg", 300)
    )
    def test_timeout(self, mock_run) -> None:
        asm = VideoAssembler()
        result = asm._run_ffmpeg_simple(["ffmpeg"], "/tmp/audio.mp3", "/tmp/out.mp4")
        assert result.success is False
        assert "timeout" in result.error.lower()

    @patch("kora.engines.video.subprocess.run", side_effect=RuntimeError("disk full"))
    def test_general_exception(self, mock_run) -> None:
        asm = VideoAssembler()
        result = asm._run_ffmpeg_simple(["ffmpeg"], "/tmp/audio.mp3", "/tmp/out.mp4")
        assert result.success is False
        assert "disk full" in result.error

    @patch("kora.engines.video.subprocess.run")
    def test_output_file_missing_after_success(self, mock_run) -> None:
        mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")
        asm = VideoAssembler()
        with patch.object(asm, "_get_duration", return_value=5.0):
            result = asm._run_ffmpeg_simple(["ffmpeg"], "/tmp/audio.mp3", "/tmp/out.mp4")
            assert result.success is True
            assert result.file_size_bytes == 0


class TestRunFFmpegWithProgress:
    @patch("kora.engines.video.subprocess.Popen")
    def test_success_with_progress(self, mock_popen) -> None:
        with TemporaryDirectory() as tmpdir:
            audio = Path(tmpdir) / "test.mp3"
            audio.write_bytes(b"\x00" * 100)
            output = Path(tmpdir) / "out.mp4"
            output.write_bytes(b"\x00" * 500)

            proc = MagicMock()
            proc.stdout.__iter__ = MagicMock(
                return_value=iter(
                    [
                        "out_time_ms=2500000",
                        "progress=end",
                    ]
                )
            )
            proc.wait.return_value = None
            proc.returncode = 0
            proc.stderr = MagicMock()
            proc.stderr.read.return_value = ""
            mock_popen.return_value = proc

            callback = MagicMock()
            asm = VideoAssembler()
            with patch.object(asm, "_get_duration", return_value=5.0):
                result = asm._run_ffmpeg_with_progress(
                    ["ffmpeg", "-progress", "pipe:1"], str(audio), str(output), callback
                )
                assert result.success is True
                assert result.duration_seconds == 5.0
                assert callback.called

    @patch("kora.engines.video.subprocess.Popen")
    def test_failure_nonzero(self, mock_popen) -> None:
        proc = MagicMock()
        proc.stdout.__iter__ = MagicMock(return_value=iter([]))
        proc.wait.return_value = None
        proc.returncode = 1
        proc.stderr = MagicMock()
        proc.stderr.read.return_value = "ffmpeg error"
        mock_popen.return_value = proc

        callback = MagicMock()
        asm = VideoAssembler()
        with patch.object(asm, "_get_duration", return_value=5.0):
            result = asm._run_ffmpeg_with_progress(
                ["ffmpeg"], "/tmp/audio.mp3", "/tmp/out.mp4", callback
            )
            assert result.success is False
            assert "code 1" in result.error

    @patch("kora.engines.video.subprocess.Popen")
    def test_timeout(self, mock_popen) -> None:
        proc = MagicMock()
        proc.stdout.__iter__ = MagicMock(return_value=iter([]))
        proc.wait.side_effect = subprocess.TimeoutExpired("ffmpeg", 300)
        proc.kill.return_value = None
        mock_popen.return_value = proc

        callback = MagicMock()
        asm = VideoAssembler()
        with patch.object(asm, "_get_duration", return_value=5.0):
            result = asm._run_ffmpeg_with_progress(
                ["ffmpeg"], "/tmp/audio.mp3", "/tmp/out.mp4", callback
            )
            assert result.success is False
            assert "timeout" in result.error.lower()
            proc.kill.assert_called_once()

    @patch("kora.engines.video.subprocess.Popen")
    def test_progress_with_no_duration(self, mock_popen) -> None:
        proc = MagicMock()
        proc.stdout.__iter__ = MagicMock(return_value=iter(["out_time_ms=5000000", "progress=end"]))
        proc.wait.return_value = None
        proc.returncode = 0
        proc.stderr = MagicMock()
        proc.stderr.read.return_value = ""
        mock_popen.return_value = proc

        callback = MagicMock()
        asm = VideoAssembler()
        with patch.object(asm, "_get_duration", return_value=0.0):
            result = asm._run_ffmpeg_with_progress(
                ["ffmpeg"], "/tmp/audio.mp3", "/tmp/out.mp4", callback
            )
            assert result.success is True
            # With 0 duration, callback is not called because pct calculation is skipped
            assert not callback.called

    @patch("kora.engines.video.subprocess.Popen")
    def test_progress_parse_error_ignored(self, mock_popen) -> None:
        proc = MagicMock()
        proc.stdout.__iter__ = MagicMock(return_value=iter(["out_time_ms=garbage", "progress=end"]))
        proc.wait.return_value = None
        proc.returncode = 0
        proc.stderr = MagicMock()
        proc.stderr.read.return_value = ""
        mock_popen.return_value = proc

        callback = MagicMock()
        asm = VideoAssembler()
        with patch.object(asm, "_get_duration", return_value=5.0):
            result = asm._run_ffmpeg_with_progress(
                ["ffmpeg"], "/tmp/audio.mp3", "/tmp/out.mp4", callback
            )
            assert result.success is True

    @patch("kora.engines.video.subprocess.Popen")
    def test_general_exception(self, mock_popen) -> None:
        mock_popen.side_effect = RuntimeError("spawn failed")
        callback = MagicMock()
        asm = VideoAssembler()
        with patch.object(asm, "_get_duration", return_value=5.0):
            result = asm._run_ffmpeg_with_progress(
                ["ffmpeg"], "/tmp/audio.mp3", "/tmp/out.mp4", callback
            )
            assert result.success is False
            assert "spawn failed" in result.error


class TestAssembleFromAudioWithProgress:
    @patch("kora.engines.video.subprocess.Popen")
    def test_progress_callback_routed(self, mock_popen) -> None:
        with TemporaryDirectory() as tmpdir:
            audio = Path(tmpdir) / "test.mp3"
            audio.write_bytes(b"\x00" * 100)
            output = Path(tmpdir) / "out.mp4"

            proc = MagicMock()
            proc.stdout.__iter__ = MagicMock(return_value=iter(["progress=end"]))
            proc.wait.return_value = None
            proc.returncode = 0
            proc.stderr = MagicMock()
            proc.stderr.read.return_value = ""
            mock_popen.return_value = proc

            callback = MagicMock()
            asm = VideoAssembler()
            with patch.object(asm, "_get_duration", return_value=5.0):
                result = asm.assemble_from_audio(
                    str(audio), str(output), progress_callback=callback
                )
                assert result.success is True
                # Verify progress pipe args were inserted
                call_args = mock_popen.call_args[0][0]
                assert "-progress" in call_args
                assert "pipe:1" in call_args


class TestAssembleTimeline:
    @patch("kora.engines.video.subprocess.run")
    def test_single_file_delegates_to_assemble(self, mock_run) -> None:
        with TemporaryDirectory() as tmpdir:
            audio = Path(tmpdir) / "test.mp3"
            audio.write_bytes(b"\x00" * 100)
            output = Path(tmpdir) / "out.mp4"
            output.write_bytes(b"\x00" * 500)

            mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")
            asm = VideoAssembler()
            with patch.object(asm, "_get_duration", return_value=5.0):
                result = asm.assemble_timeline([str(audio)], str(output))
                assert result.success is True

    @patch("kora.engines.video.subprocess.Popen")
    @patch("kora.engines.video.subprocess.run")
    def test_multi_file_concat(self, mock_run, mock_popen) -> None:
        with TemporaryDirectory() as tmpdir:
            audio1 = Path(tmpdir) / "a1.mp3"
            audio2 = Path(tmpdir) / "a2.mp3"
            audio1.write_bytes(b"\x00" * 100)
            audio2.write_bytes(b"\x00" * 100)
            output = Path(tmpdir) / "out.mp4"
            output.write_bytes(b"\x00" * 500)

            # First run is the concat step
            mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")

            proc = MagicMock()
            proc.stdout.__iter__ = MagicMock(return_value=iter(["progress=end"]))
            proc.wait.return_value = None
            proc.returncode = 0
            proc.stderr = MagicMock()
            proc.stderr.read.return_value = ""
            mock_popen.return_value = proc

            asm = VideoAssembler()
            with patch.object(asm, "_get_duration", return_value=5.0):
                result = asm.assemble_timeline([str(audio1), str(audio2)], str(output))
                assert result.success is True

    @patch("kora.engines.video.subprocess.run")
    def test_multi_file_concat_failure(self, mock_run) -> None:
        with TemporaryDirectory() as tmpdir:
            audio1 = Path(tmpdir) / "a1.mp3"
            audio2 = Path(tmpdir) / "a2.mp3"
            audio1.write_bytes(b"\x00" * 100)
            audio2.write_bytes(b"\x00" * 100)
            output = Path(tmpdir) / "out.mp4"

            mock_run.return_value = MagicMock(returncode=1, stdout="", stderr="concat error")
            asm = VideoAssembler()
            # The concat step runs subprocess.run directly - if it fails the whole thing fails
            result = asm.assemble_timeline([str(audio1), str(audio2)], str(output))
            # After concat failure, it tries to run the final step which will also fail
            assert result.success is False

    @patch("kora.engines.video.subprocess.Popen")
    @patch("kora.engines.video.subprocess.run")
    def test_multi_file_with_progress(self, mock_run, mock_popen) -> None:
        with TemporaryDirectory() as tmpdir:
            audio1 = Path(tmpdir) / "a1.mp3"
            audio2 = Path(tmpdir) / "a2.mp3"
            audio1.write_bytes(b"\x00" * 100)
            audio2.write_bytes(b"\x00" * 100)
            output = Path(tmpdir) / "out.mp4"
            output.write_bytes(b"\x00" * 500)

            mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")
            proc = MagicMock()
            proc.stdout.__iter__ = MagicMock(return_value=iter(["progress=end"]))
            proc.wait.return_value = None
            proc.returncode = 0
            proc.stderr = MagicMock()
            proc.stderr.read.return_value = ""
            mock_popen.return_value = proc

            callback = MagicMock()
            asm = VideoAssembler()
            with patch.object(asm, "_get_duration", return_value=5.0):
                result = asm.assemble_timeline(
                    [str(audio1), str(audio2)], str(output), progress_callback=callback
                )
                assert result.success is True
