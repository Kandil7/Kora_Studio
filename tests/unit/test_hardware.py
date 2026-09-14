"""Tests for hardware detection module.

Reference: docs/13-hardware-vram-profile.md, docs/31-hardware-benchmark-protocol.md
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from kora.core.hardware import (
    GPUInfo,
    detect_compute_capability,
    detect_ffmpeg,
    detect_gpu,
    detect_pytorch,
    detect_system_info,
)


class TestGPUInfo:
    """GPUInfo dataclass tests."""

    def test_default_values(self) -> None:
        gpu = GPUInfo()
        assert gpu.name == "unknown"
        assert gpu.vram_total_mb == 0
        assert gpu.vram_total_gb == 0.0

    def test_vram_conversion(self) -> None:
        gpu = GPUInfo(vram_total_mb=16384, vram_free_mb=12000, vram_used_mb=4384)
        assert gpu.vram_total_gb == pytest.approx(16.0)
        assert gpu.vram_free_gb == pytest.approx(11.72, abs=0.01)
        assert gpu.vram_used_gb == pytest.approx(4.28, abs=0.01)


class TestDetectGPU:
    """GPU detection via nvidia-smi."""

    @patch("subprocess.run")
    def test_parse_rtx5000_output(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="Quadro RTX 5000, 580.92, 16384, 12184, 3964, 49, 22\n",
        )
        gpu = detect_gpu()
        assert gpu.name == "Quadro RTX 5000"
        assert gpu.driver_version == "580.92"
        assert gpu.vram_total_mb == 16384
        assert gpu.vram_free_mb == 12184
        assert gpu.vram_used_mb == 3964
        assert gpu.temperature_c == 49
        assert gpu.utilization_pct == 22

    @patch("subprocess.run")
    def test_nvidia_smi_not_found(self, mock_run: MagicMock) -> None:
        mock_run.side_effect = FileNotFoundError
        gpu = detect_gpu()
        assert gpu.name == "unknown"

    @patch("subprocess.run")
    def test_nvidia_smi_timeout(self, mock_run: MagicMock) -> None:
        import subprocess

        mock_run.side_effect = subprocess.TimeoutExpired(cmd="nvidia-smi", timeout=10)
        gpu = detect_gpu()
        assert gpu.name == "unknown"

    @patch("subprocess.run")
    def test_nvidia_smi_error_code(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(returncode=1, stdout="", stderr="error")
        gpu = detect_gpu()
        assert gpu.name == "unknown"

    @patch("subprocess.run")
    def test_partial_output(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(returncode=0, stdout="RTX 4090, 535.129, 24576\n")
        gpu = detect_gpu()
        assert gpu.name == "unknown"  # less than 7 fields


class TestDetectComputeCapability:
    """Compute capability detection."""

    @patch("subprocess.run")
    def test_returns_cc(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(returncode=0, stdout="7.5\n")
        assert detect_compute_capability() == "7.5"

    @patch("subprocess.run")
    def test_not_found(self, mock_run: MagicMock) -> None:
        mock_run.side_effect = FileNotFoundError
        assert detect_compute_capability() == "unknown"


class TestDetectPytorch:
    """PyTorch detection."""

    @patch("kora.core.hardware.torch", create=True)
    def test_pytorch_with_cuda(self, mock_torch: MagicMock) -> None:
        mock_torch.__version__ = "2.11.0+cu128"
        mock_torch.cuda.is_available.return_value = True
        mock_torch.version.cuda = "12.8"

        with patch.dict("sys.modules", {"torch": mock_torch}):
            version, cuda_ok, cuda_ver = detect_pytorch()
            assert "2.11" in version
            assert cuda_ok is True
            assert cuda_ver == "12.8"

    def test_pytorch_not_installed(self) -> None:
        import sys

        torch_backup = sys.modules.pop("torch", None)
        try:
            with patch.dict("sys.modules", {"torch": None}):
                version, cuda_ok, cuda_ver = detect_pytorch()
                assert version == ""
                assert cuda_ok is False
        finally:
            if torch_backup is not None:
                sys.modules["torch"] = torch_backup


class TestDetectFfmpeg:
    """FFmpeg detection."""

    @patch("subprocess.run")
    def test_ffmpeg_found(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="ffmpeg version 9.0.1-full_build-www.gyan.dev\n",
        )
        result = detect_ffmpeg()
        assert "ffmpeg version 9.0.1" in result

    @patch("subprocess.run")
    def test_ffmpeg_not_found(self, mock_run: MagicMock) -> None:
        mock_run.side_effect = FileNotFoundError
        assert detect_ffmpeg() == ""


class TestDetectSystemInfo:
    """Full system info gathering."""

    @patch("kora.core.hardware.detect_ffmpeg", return_value="ffmpeg version 9.0.1")
    @patch("kora.core.hardware.detect_pytorch", return_value=("2.11.0", True, "12.8"))
    @patch("kora.core.hardware.detect_compute_capability", return_value="7.5")
    @patch("kora.core.hardware.detect_gpu")
    def test_full_detection(
        self, mock_gpu: MagicMock, mock_cc: MagicMock, mock_pt: MagicMock, mock_ff: MagicMock
    ) -> None:
        mock_gpu.return_value = GPUInfo(
            name="Quadro RTX 5000",
            driver_version="580.92",
            vram_total_mb=16384,
            vram_free_mb=12000,
        )

        info = detect_system_info()
        assert info.gpu.name == "Quadro RTX 5000"
        assert info.pytorch_version == "2.11.0"
        assert info.cuda_available is True
        assert info.ffmpeg_version == "ffmpeg version 9.0.1"
        assert info.total_ram_gb > 0
        assert info.disk_free_gb > 0
