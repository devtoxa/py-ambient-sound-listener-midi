import tkinter as tk
from tkinter import ttk, messagebox
import sounddevice as sd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import sys


# --- 주파수(Hz)를 MIDI 노트 번호와 이름으로 변환하는 함수 ---
def hz_to_midi(hz):
    if hz <= 0:
        return 0, "None"
    midi_num = int(round(69 + 12 * np.log2(hz / 440.0)))
    note_names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    name = note_names[midi_num % 12]
    octave = (midi_num // 12) - 1
    return midi_num, f"{name}{octave}"


# --- 1단계: 장치 선택 및 샘플레이트 설정 GUI 창 ---
class DeviceSelectApp:
    def __init__(self, root):
        self.root = root
        self.root.title("오디오 장치 및 샘플레이트 선택")
        self.root.geometry("580x420")
        self.root.resizable(True, True)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.in_devs, self.out_devs = self.get_devices()

        self.selected_in_idx = None
        self.selected_out_idx = None
        self.selected_samplerate = 44100

        self.create_widgets()

    def get_devices(self):
        devices = sd.query_devices()
        in_devs = []
        out_devs = []
        for idx, dev in enumerate(devices):
            if dev["max_input_channels"] > 0:
                in_devs.append((idx, dev["name"], dev["default_samplerate"]))
            if dev["max_output_channels"] > 0:
                out_devs.append((idx, dev["name"], dev["default_samplerate"]))
        return in_devs, out_devs

    def create_widgets(self):
        self.root.rowconfigure(0, weight=1)
        self.root.columnconfigure(0, weight=1)

        main_frame = tk.Frame(self.root, padx=20, pady=20)
        main_frame.grid(row=0, column=0, sticky="nsew")

        main_frame.rowconfigure(5, weight=1)
        main_frame.columnconfigure(0, weight=1)

        lbl_title = tk.Label(
            main_frame,
            text="오디오 장치 및 샘플레이트 설정",
            font=("Arial", 13, "bold"),
        )
        lbl_title.grid(row=0, column=0, pady=(0, 20), sticky="w")

        frame_in = tk.Frame(main_frame)
        frame_in.grid(row=1, column=0, sticky="ew", pady=8)
        frame_in.columnconfigure(1, weight=1)

        tk.Label(frame_in, text="마이크 (입력):", width=14, anchor="w").grid(
            row=0, column=0, sticky="w"
        )
        self.in_names = [f"[{idx}] {name}" for idx, name, _ in self.in_devs]
        self.combo_in = ttk.Combobox(frame_in, values=self.in_names, state="readonly")
        if self.in_names:
            self.combo_in.current(0)
            self.combo_in.bind("<<ComboboxSelected>>", self.sync_samplerate)
        self.combo_in.grid(row=0, column=1, sticky="ew", padx=5)

        frame_out = tk.Frame(main_frame)
        frame_out.grid(row=2, column=0, sticky="ew", pady=8)
        frame_out.columnconfigure(1, weight=1)

        tk.Label(frame_out, text="스피커 (출력):", width=14, anchor="w").grid(
            row=0, column=0, sticky="w"
        )
        self.out_names = [f"[{idx}] {name}" for idx, name, _ in self.out_devs]
        self.combo_out = ttk.Combobox(
            frame_out, values=self.out_names, state="readonly"
        )
        if self.out_names:
            self.combo_out.current(0)
        self.combo_out.grid(row=0, column=1, sticky="ew", padx=5)

        frame_sr = tk.Frame(main_frame)
        frame_sr.grid(row=3, column=0, sticky="ew", pady=8)
        frame_sr.columnconfigure(1, weight=1)

        tk.Label(frame_sr, text="샘플레이트 (Hz):", width=14, anchor="w").grid(
            row=0, column=0, sticky="w"
        )
        self.samplerates = [
            "44100 Hz (CD 음질)",
            "48000 Hz (기본/영상)",
            "96000 Hz (고음질)",
        ]
        self.combo_sr = ttk.Combobox(
            frame_sr, values=self.samplerates, state="readonly"
        )
        self.combo_sr.current(1)
        self.combo_sr.grid(row=0, column=1, sticky="ew", padx=5)

        btn_sync = tk.Button(
            main_frame,
            text="장치 기본 샘플레이트 자동 동기화",
            bg="#2196F3",
            fg="white",
            font=("Arial", 9, "bold"),
            command=self.sync_samplerate,
        )
        btn_sync.grid(row=4, column=0, sticky="ew", pady=(5, 15))

        btn_start = tk.Button(
            main_frame,
            text="MIDI 폭포수 뷰 시작",
            bg="#4CAF50",
            fg="white",
            font=("Arial", 11, "bold"),
            command=self.on_start,
        )
        btn_start.grid(row=5, column=0, sticky="ew", ipady=5)

        self.sync_samplerate()

    def sync_samplerate(self, event=None):
        if not self.in_devs:
            return
        in_sel = self.combo_in.current()
        if in_sel >= 0 and in_sel < len(self.in_devs):
            dev_default_sr = int(self.in_devs[in_sel][2])
            for i, sr_str in enumerate(self.samplerates):
                if str(dev_default_sr) in sr_str:
                    self.combo_sr.current(i)
                    break

    def on_start(self):
        if not self.in_devs or not self.out_devs:
            messagebox.showerror("오류", "사용 가능한 오디오 장치가 없습니다.")
            return

        in_selection = self.combo_in.current()
        out_selection = self.combo_out.current()

        self.selected_in_idx = self.in_devs[in_selection][0]
        self.selected_out_idx = self.out_devs[out_selection][0]

        sr_text = self.combo_sr.get()
        if "44100" in sr_text:
            self.selected_samplerate = 44100
        elif "48000" in sr_text:
            self.selected_samplerate = 48000
        elif "96000" in sr_text:
            self.selected_samplerate = 96000
        else:
            self.selected_samplerate = 44100

        self.root.destroy()

    def on_close(self):
        self.root.destroy()
        sys.exit(0)


# --- 2단계: 아래에서 위로 올라오는 최적화된 MIDI 폭포수 뷰 창 ---
class MidiWaterfallApp:
    def __init__(self, root, in_idx, out_idx, samplerate):
        self.root = root
        self.root.title(f"실시간 MIDI 노트 폭포수 뷰 - 아래서 위로 ({samplerate}Hz)")
        self.root.geometry("1200x650")
        self.root.resizable(True, True)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.in_idx = in_idx
        self.out_idx = out_idx
        self.samplerate = samplerate
        self.is_closing = False

        self.buffer_size = 512
        self.latest_midi = 60
        self.current_note_str = "Silence"

        # 상단 정보 표시 패널
        control_frame = tk.Frame(self.root, bg="#f0f0f0", height=60)
        control_frame.pack(side=tk.TOP, fill=tk.X, padx=10, pady=10)

        self.midi_label = tk.Label(
            control_frame,
            text="🎵 현재 MIDI: 대기 중...",
            font=("Arial", 13, "bold"),
            fg="#D32F2F",
            bg="#f0f0f0",
        )
        self.midi_label.pack(side=tk.LEFT, padx=20, pady=10)

        # 폭포수 매트릭스 설정
        self.history_length = 40
        self.waterfall_matrix = np.zeros((self.history_length, 61))

        self.fig, self.ax = plt.subplots(figsize=(10, 5))
        # origin='lower'를 적용하여 데이터의 첫 행(인덱스 0)이 맨 아래에 오도록 설정
        self.im = self.ax.imshow(
            self.waterfall_matrix,
            aspect="auto",
            cmap="hot",
            origin="lower",
            vmin=0,
            vmax=1,
        )

        self.ax.set_title("Real-time MIDI Waterfall View (Bottom to Top)")
        self.ax.set_xlabel("MIDI Note (C2 ~ C7)")
        self.ax.set_ylabel("Time Flow (Bottom to Top)")

        self.ax.set_xticks(np.arange(0, 61, 12))
        self.ax.set_xticklabels([str(x) for x in range(36, 97, 12)])

        self.fig.patch.set_facecolor("#2e2e2e")
        self.ax.set_facecolor("black")
        self.ax.tick_params(colors="white")
        self.ax.xaxis.label.set_color("white")
        self.ax.yaxis.label.set_color("white")

        self.fig.subplots_adjust(left=0.08, right=0.95, top=0.9, bottom=0.15)

        self.canvas = FigureCanvasTkAgg(self.fig, master=self.root)
        self.canvas.get_tk_widget().pack(side=tk.BOTTOM, fill=tk.BOTH, expand=True)

        try:
            self.stream = sd.Stream(
                device=(self.in_idx, self.out_idx),
                channels=1,
                samplerate=self.samplerate,
                blocksize=self.buffer_size,
                latency="low",
                callback=self.audio_callback,
            )
            self.stream.start()
        except Exception as e:
            messagebox.showerror(
                "오디오 스트림 오류", f"장치를 여는 중 오류가 발생했습니다:\n{e}"
            )

        self.update_plot()

    def audio_callback(self, indata, outdata, frames, time_info, status):
        if self.is_closing:
            return

        processed = indata[:, 0].copy()

        # 주파수 감지 및 MIDI 노트 변환
        fft_freqs = np.fft.rfftfreq(len(processed), 1 / self.samplerate)
        fft_vals = np.abs(np.fft.rfft(processed))
        peak_idx = np.argmax(fft_vals)
        dominant_freq = fft_freqs[peak_idx]

        rms = np.sqrt(np.mean(processed**2))
        if rms > 0.02 and dominant_freq > 50:
            midi_num, note_name = hz_to_midi(dominant_freq)
            self.latest_midi = midi_num
            self.current_note_str = f"{note_name} ({midi_num})"
        else:
            self.latest_midi = -1
            self.current_note_str = "Silence"

        # 원본 사운드 그대로 스피커 출력 (순수 패스스루)
        outdata[:, 0] = processed

    def update_plot(self):
        if self.is_closing:
            return

        # 아래에서 위로 흐르도록 배열을 아래로 밀어줌 (axis=0 기준 shift)
        self.waterfall_matrix = np.roll(self.waterfall_matrix, 1, axis=0)
        # origin='lower' 환경에서 새로 들어오는 최신 데이터는 맨 아래 행(인덱스 0)에 위치시킴
        self.waterfall_matrix[0, :] = 0.0

        if 36 <= self.latest_midi <= 96:
            col_idx = self.latest_midi - 36
            self.waterfall_matrix[0, col_idx] = 1.0
            self.midi_label.config(text=f"🎵 현재 MIDI: {self.current_note_str}")
        else:
            self.midi_label.config(text="🎵 현재 MIDI: 음 없음 (Silence)")

        self.im.set_data(self.waterfall_matrix)
        self.canvas.draw_idle()

        self.root.after(50, self.update_plot)

    def on_close(self):
        self.is_closing = True
        try:
            if hasattr(self, "stream") and self.stream.active:
                self.stream.stop()
                self.stream.close()
        except Exception:
            pass

        self.root.destroy()
        sys.exit(0)


# --- 메인 실행 흐름 ---
if __name__ == "__main__":
    root_sel = tk.Tk()
    app_sel = DeviceSelectApp(root_sel)
    root_sel.mainloop()

    if app_sel.selected_in_idx is not None and app_sel.selected_out_idx is not None:
        print(
            f"선택된 마이크 ID: {app_sel.selected_in_idx}, 스피커 ID: {app_sel.selected_out_idx}, 샘플레이트: {app_sel.selected_samplerate}Hz"
        )
        root_vis = tk.Tk()
        app_vis = MidiWaterfallApp(
            root_vis,
            app_sel.selected_in_idx,
            app_sel.selected_out_idx,
            app_sel.selected_samplerate,
        )
        root_vis.mainloop()
    else:
        print("장치 선택이 취소되었습니다.")
