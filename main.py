import argparse
import json
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundcard as sc
from pynput.mouse import Button, Controller


DEFAULT_CONFIG = {
    "sample_rate": 48000,
    "block_seconds": 0.05,
    "threshold_db": -28.0,
    "freq_min_hz": 800.0,
    "freq_max_hz": 2800.0,
    "cooldown_ms": 250,
    "click_button": "left",
    "show_debug": True,
}


@dataclass
class Config:
    sample_rate: int
    block_seconds: float
    threshold_db: float
    freq_min_hz: float
    freq_max_hz: float
    cooldown_ms: int
    click_button: str
    show_debug: bool

    @staticmethod
    def from_dict(data: dict) -> "Config":
        merged = {**DEFAULT_CONFIG, **(data or {})}
        return Config(
            sample_rate=int(merged["sample_rate"]),
            block_seconds=float(merged["block_seconds"]),
            threshold_db=float(merged["threshold_db"]),
            freq_min_hz=float(merged["freq_min_hz"]),
            freq_max_hz=float(merged["freq_max_hz"]),
            cooldown_ms=int(merged["cooldown_ms"]),
            click_button=str(merged["click_button"]).lower(),
            show_debug=bool(merged["show_debug"]),
        )


class AudioClicker:
    def __init__(self, config: Config) -> None:
        self.config = config
        self.mouse = Controller()
        self.last_click_ts = 0.0

    def _rms_db(self, samples: np.ndarray) -> float:
        eps = 1e-12
        rms = np.sqrt(np.mean(np.square(samples)) + eps)
        return 20.0 * np.log10(rms + eps)

    def _dominant_freq(self, samples: np.ndarray, sample_rate: int) -> float:
        window = np.hanning(len(samples))
        windowed = samples * window
        spectrum = np.fft.rfft(windowed)
        magnitudes = np.abs(spectrum)
        if len(magnitudes) < 2:
            return 0.0
        peak_idx = int(np.argmax(magnitudes[1:]) + 1)
        freqs = np.fft.rfftfreq(len(samples), d=1.0 / sample_rate)
        return float(freqs[peak_idx])

    def _button(self) -> Button:
        if self.config.click_button == "right":
            return Button.right
        if self.config.click_button == "middle":
            return Button.middle
        return Button.left

    def should_click(self, mono_block: np.ndarray) -> tuple[bool, float, float]:
        level_db = self._rms_db(mono_block)
        peak_hz = self._dominant_freq(mono_block, self.config.sample_rate)

        level_ok = level_db >= self.config.threshold_db
        freq_ok = self.config.freq_min_hz <= peak_hz <= self.config.freq_max_hz
        ready_by_cooldown = (time.time() - self.last_click_ts) * 1000.0 >= self.config.cooldown_ms

        return level_ok and freq_ok and ready_by_cooldown, level_db, peak_hz

    def click(self) -> None:
        self.mouse.click(self._button(), 1)
        self.last_click_ts = time.time()

    def run(self) -> None:
        speaker = sc.default_speaker()
        if speaker is None:
            raise RuntimeError("未找到默认扬声器，无法启动 loopback 录音。")

        block_frames = max(256, int(self.config.sample_rate * self.config.block_seconds))
        print("=" * 60)
        print("游戏音频自动点击器已启动")
        print(f"Loopback 设备: {speaker.name}")
        print(f"触发阈值: {self.config.threshold_db} dB")
        print(f"目标频段: {self.config.freq_min_hz}-{self.config.freq_max_hz} Hz")
        print(f"冷却时间: {self.config.cooldown_ms} ms")
        print("按 Ctrl + C 停止")
        print("=" * 60)

        with speaker.recorder(samplerate=self.config.sample_rate, channels=2) as rec:
            while True:
                block = rec.record(numframes=block_frames)
                mono = np.mean(block, axis=1)

                fire, db, hz = self.should_click(mono)
                if self.config.show_debug:
                    print(f"dB={db:6.2f} | peak={hz:7.1f}Hz | trigger={fire}", end="\r", flush=True)

                if fire:
                    self.click()
                    if self.config.show_debug:
                        print(f"\n触发点击 -> dB={db:.2f}, peak={hz:.1f}Hz")


def load_config(path: Path) -> Config:
    if not path.exists():
        path.write_text(json.dumps(DEFAULT_CONFIG, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"已生成默认配置文件: {path}")
    with path.open("r", encoding="utf-8") as f:
        return Config.from_dict(json.load(f))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="基于系统音频 loopback 的实时自动点击工具")
    parser.add_argument("--config", type=Path, default=Path("config.json"), help="配置文件路径")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_config(args.config)
    AudioClicker(config).run()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n已停止。")
