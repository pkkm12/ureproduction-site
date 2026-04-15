import { useState, useEffect, useRef, useCallback } from "react";
import axios from "axios";
import { toast } from "sonner";
import { Slider } from "@/components/ui/slider";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/select";
import {
  Tooltip, TooltipContent, TooltipProvider, TooltipTrigger,
} from "@/components/ui/tooltip";
import {
  Play, Pause, Download, Trash2, Zap, Upload, Music, Loader2,
  RefreshCw, FileAudio, X, ChevronDown,
} from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const SAMPLE_TYPES = [
  { id: "kick", label: "KICK", req: true },
  { id: "snare", label: "SNARE", req: true },
  { id: "clap", label: "CLAP", req: false },
  { id: "hihat", label: "HI-HAT", req: true },
  { id: "openhat", label: "OPEN HAT", req: false },
  { id: "perc", label: "PERC", req: false },
  { id: "bass808", label: "808 BASS", req: false },
  { id: "fx", label: "FX", req: false },
];

const STYLES = [
  { id: "dark_trap", label: "DARK TRAP" },
  { id: "melodic_trap", label: "MELODIC TRAP" },
  { id: "aggressive_trap", label: "AGGRESSIVE" },
  { id: "sad_piano_trap", label: "SAD PIANO" },
  { id: "drill", label: "DRILL" },
];

const KEYS = ["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"];
const SCALE_OPTIONS = [
  { id: "minor", label: "Minor" },
  { id: "minor_pentatonic", label: "Pentatonic" },
  { id: "harmonic_minor", label: "Harmonic" },
  { id: "phrygian", label: "Phrygian" },
];

const DURATIONS = [
  { value: 60, label: "1:00" },
  { value: 120, label: "2:00" },
  { value: 150, label: "2:30" },
  { value: 180, label: "3:00" },
  { value: 210, label: "3:30" },
  { value: 240, label: "4:00" },
];

const SEC_COLORS = {
  intro: "bg-[#27272A]",
  verse: "bg-[#4361EE]/60",
  chorus: "bg-[#F94144]/70",
  outro: "bg-[#27272A]",
};

function SampleSlot({ type, label, required, isLoaded, filename, onUpload, onDelete }) {
  const fileRef = useRef(null);
  const [dragOver, setDragOver] = useState(false);

  const handleDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files[0];
    if (file && file.name.toLowerCase().endsWith(".wav")) onUpload(type, file);
    else toast.error("Fichier WAV uniquement");
  };

  return (
    <div
      data-testid={`sample-slot-${type}`}
      onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
      onDragLeave={() => setDragOver(false)}
      onDrop={handleDrop}
      onClick={() => !isLoaded && fileRef.current?.click()}
      className={`relative rounded-sm border p-3 cursor-pointer transition-all duration-150 group
        ${isLoaded ? "border-[#10B981]/50 bg-[#10B981]/5" : dragOver ? "border-[#F94144] bg-[#F94144]/5" : "border-[#27272A] bg-[#121214] hover:border-[#3f3f46]"}`}
    >
      <input ref={fileRef} type="file" accept=".wav" className="hidden"
        onChange={(e) => { if (e.target.files[0]) onUpload(type, e.target.files[0]); }} />
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2 min-w-0">
          <FileAudio className={`w-3.5 h-3.5 flex-shrink-0 ${isLoaded ? "text-[#10B981]" : "text-[#8A8A93]"}`} />
          <span className="font-mono text-[10px] tracking-[0.15em] uppercase text-white truncate">{label}</span>
          {required && !isLoaded && <span className="text-[8px] text-[#F94144] font-mono">*</span>}
        </div>
        {isLoaded ? (
          <button data-testid={`delete-sample-${type}`}
            onClick={(e) => { e.stopPropagation(); onDelete(type); }}
            className="opacity-0 group-hover:opacity-100 transition-opacity">
            <X className="w-3 h-3 text-[#8A8A93] hover:text-[#F94144]" />
          </button>
        ) : (
          <Upload className="w-3 h-3 text-[#8A8A93]" />
        )}
      </div>
      {isLoaded && filename && (
        <p className="font-mono text-[8px] text-[#8A8A93] mt-1 truncate">{filename}</p>
      )}
    </div>
  );
}

function StructurePreview({ structure }) {
  if (!structure || structure.length === 0) return null;
  const totalBars = structure.reduce((sum, [, b]) => sum + b, 0);
  return (
    <div data-testid="structure-preview" className="flex gap-[2px] h-8 rounded-sm overflow-hidden">
      {structure.map(([sec, bars], i) => (
        <Tooltip key={i}>
          <TooltipTrigger asChild>
            <div className={`${SEC_COLORS[sec] || "bg-[#27272A]"} flex items-center justify-center transition-all`}
              style={{ width: `${(bars / totalBars) * 100}%` }}>
              <span className="font-mono text-[8px] uppercase tracking-wider text-white/80 truncate px-1">
                {sec}
              </span>
            </div>
          </TooltipTrigger>
          <TooltipContent className="bg-[#121214] border-[#27272A] text-white font-mono text-xs">
            {sec.toUpperCase()} - {bars} bars
          </TooltipContent>
        </Tooltip>
      ))}
    </div>
  );
}

function WaveformDisplay({ data, isPlaying, currentTime, duration }) {
  const count = data?.length || 0;
  const progress = duration > 0 ? currentTime / duration : 0;
  const activeBar = Math.floor(progress * count);
  if (!data || count === 0) {
    return (
      <div data-testid="waveform-empty" className="flex items-center justify-center h-full">
        <p className="font-mono text-xs tracking-[0.2em] uppercase text-[#8A8A93]">AUCUN BEAT</p>
      </div>
    );
  }
  return (
    <div data-testid="waveform-display" className="flex items-end gap-[1px] h-full px-1">
      {data.map((v, i) => (
        <div key={i} className="waveform-bar flex-1 min-w-[1px] rounded-sm origin-bottom"
          style={{ height: `${Math.max(2, v * 100)}%`, backgroundColor: i <= activeBar ? "#F94144" : "#27272A" }} />
      ))}
    </div>
  );
}

function LoadingWaveform() {
  return (
    <div data-testid="loading-waveform" className="flex items-end justify-center gap-1 h-full">
      {Array.from({ length: 12 }).map((_, i) => (
        <div key={i} className="loading-bar w-1.5 bg-[#F94144] rounded-sm origin-bottom"
          style={{ height: "60%", animationDelay: `${i * 0.08}s` }} />
      ))}
    </div>
  );
}

export default function BeatGenerator() {
  const [samples, setSamples] = useState({});
  const [sampleFiles, setSampleFiles] = useState({});
  const [bpm, setBpm] = useState(140);
  const [duration, setDuration] = useState(180);
  const [style, setStyle] = useState("dark_trap");
  const [musKey, setMusKey] = useState("C");
  const [scale, setScale] = useState("minor");
  const [isGenerating, setIsGenerating] = useState(false);
  const [currentBeat, setCurrentBeat] = useState(null);
  const [beats, setBeats] = useState([]);
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [audioDuration, setAudioDuration] = useState(0);
  const [progress, setProgress] = useState(0);
  const [stemOpen, setStemOpen] = useState(false);
  const audioRef = useRef(null);
  const progressRef = useRef(null);

  const fetchSamples = useCallback(async () => {
    try {
      const res = await axios.get(`${API}/samples`);
      const map = {}; const files = {};
      res.data.forEach((s) => { map[s.type] = s.loaded; if (s.loaded) files[s.type] = s.filename; });
      setSamples(map); setSampleFiles(files);
    } catch (e) { console.error(e); }
  }, []);

  const fetchBeats = useCallback(async () => {
    try { const res = await axios.get(`${API}/beats`); setBeats(res.data); }
    catch (e) { console.error(e); }
  }, []);

  useEffect(() => { fetchSamples(); fetchBeats(); }, [fetchSamples, fetchBeats]);
  useEffect(() => {
    return () => { if (progressRef.current) clearInterval(progressRef.current); if (audioRef.current) audioRef.current.pause(); };
  }, []);

  const handleSampleUpload = async (type, file) => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("sample_type", type);
    try {
      await axios.post(`${API}/samples/upload`, fd);
      toast.success(`${type.toUpperCase()} charge`);
      fetchSamples();
    } catch (e) { toast.error("Erreur upload"); }
  };

  const handleSampleDelete = async (type) => {
    try { await axios.delete(`${API}/samples/${type}`); fetchSamples(); toast.success(`${type.toUpperCase()} supprime`); }
    catch (e) { toast.error("Erreur suppression"); }
  };

  const startProgress = () => {
    if (progressRef.current) clearInterval(progressRef.current);
    progressRef.current = setInterval(() => {
      if (audioRef.current) {
        setCurrentTime(audioRef.current.currentTime);
        if (audioRef.current.duration) setProgress((audioRef.current.currentTime / audioRef.current.duration) * 100);
      }
    }, 50);
  };

  const handleGenerate = async () => {
    setIsGenerating(true); setProgress(0);
    if (audioRef.current) { audioRef.current.pause(); setIsPlaying(false); }
    try {
      const res = await axios.post(`${API}/beats/generate`, { bpm, duration, style, key: musKey, scale }, { timeout: 120000 });
      setCurrentBeat(res.data);
      toast.success("Beat genere !");
      fetchBeats();
    } catch (e) { console.error(e); toast.error("Erreur generation"); }
    finally { setIsGenerating(false); }
  };

  const handlePlay = () => {
    if (!currentBeat) return;
    if (audioRef.current && isPlaying) { audioRef.current.pause(); setIsPlaying(false); if (progressRef.current) clearInterval(progressRef.current); return; }
    if (audioRef.current && !isPlaying) { audioRef.current.play(); setIsPlaying(true); startProgress(); return; }
    const audio = new Audio(`${API}/beats/${currentBeat.id}/audio`);
    audioRef.current = audio;
    audio.onloadedmetadata = () => setAudioDuration(audio.duration);
    audio.onended = () => { setIsPlaying(false); setCurrentTime(0); setProgress(0); if (progressRef.current) clearInterval(progressRef.current); };
    audio.play(); setIsPlaying(true); startProgress();
  };

  const handleDownload = (type = "master") => {
    if (!currentBeat) return;
    const link = document.createElement("a");
    link.href = type === "master" ? `${API}/beats/${currentBeat.id}/audio` : `${API}/beats/${currentBeat.id}/stem/${type}`;
    link.download = type === "master" ? currentBeat.filename : `${type}_${currentBeat.id.slice(0, 8)}.wav`;
    document.body.appendChild(link); link.click(); document.body.removeChild(link);
    toast.success(`Telechargement: ${type.toUpperCase()}`);
  };

  const handleDownloadInfo = () => {
    if (!currentBeat) return;
    const link = document.createElement("a");
    link.href = `${API}/beats/${currentBeat.id}/info`;
    link.download = `info_${currentBeat.id.slice(0, 8)}.json`;
    document.body.appendChild(link); link.click(); document.body.removeChild(link);
  };

  const handleDelete = async (id) => {
    try {
      await axios.delete(`${API}/beats/${id}`);
      if (currentBeat?.id === id) { setCurrentBeat(null); if (audioRef.current) { audioRef.current.pause(); audioRef.current = null; } setIsPlaying(false); }
      fetchBeats(); toast.success("Beat supprime");
    } catch (e) { toast.error("Erreur suppression"); }
  };

  const loadBeat = (beat) => {
    if (audioRef.current) { audioRef.current.pause(); audioRef.current = null; }
    setIsPlaying(false); setCurrentTime(0); setProgress(0); setCurrentBeat(beat);
  };

  const fmt = (s) => `${Math.floor(s / 60)}:${Math.floor(s % 60).toString().padStart(2, "0")}`;

  return (
    <TooltipProvider>
      <div className="relative z-10 w-full max-w-7xl mx-auto px-4 md:px-6 py-6">
        {/* Header */}
        <header data-testid="app-header" className="flex items-center justify-between mb-6">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 bg-[#F94144] rounded-sm flex items-center justify-center">
              <Zap className="w-5 h-5 text-white" strokeWidth={2.5} />
            </div>
            <div>
              <h1 className="font-heading text-xl font-black tracking-tighter uppercase text-white">TRAP STUDIO PRO</h1>
              <p className="font-mono text-[9px] tracking-[0.2em] uppercase text-[#8A8A93]">BEATMAKER ENGINE</p>
            </div>
          </div>
          <span className="font-mono text-xs text-[#8A8A93]">v2.0</span>
        </header>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
          {/* LEFT: Samples */}
          <div className="lg:col-span-3 space-y-3">
            <div className="control-panel rounded-sm p-4">
              <div className="flex items-center gap-2 mb-3">
                <Music className="w-3 h-3 text-[#8A8A93]" />
                <span className="font-mono text-xs tracking-[0.2em] uppercase text-[#8A8A93]">SAMPLES</span>
              </div>
              <div className="grid grid-cols-2 gap-2">
                {SAMPLE_TYPES.map((st) => (
                  <SampleSlot key={st.id} type={st.id} label={st.label} required={st.req}
                    isLoaded={!!samples[st.id]} filename={sampleFiles[st.id]}
                    onUpload={handleSampleUpload} onDelete={handleSampleDelete} />
                ))}
              </div>
              <p className="font-mono text-[8px] text-[#8A8A93] mt-3">
                * Samples optionnels - des sons generiques seront utilises si non importes
              </p>
            </div>
          </div>

          {/* MIDDLE: Controls */}
          <div className="lg:col-span-4 space-y-3">
            {/* BPM */}
            <div data-testid="bpm-control" className="control-panel rounded-sm p-4">
              <div className="flex items-center justify-between mb-3">
                <span className="font-mono text-xs tracking-[0.2em] uppercase text-[#8A8A93]">BPM</span>
                <span data-testid="bpm-value" className="font-mono text-2xl font-medium text-white">{bpm}</span>
              </div>
              <div className="slider-custom">
                <Slider data-testid="bpm-slider" value={[bpm]} onValueChange={(v) => setBpm(v[0])} min={60} max={200} step={1} />
              </div>
              <div className="flex justify-between mt-1">
                <span className="font-mono text-[9px] text-[#8A8A93]">60</span>
                <span className="font-mono text-[9px] text-[#8A8A93]">200</span>
              </div>
            </div>

            {/* Duration + Style */}
            <div className="grid grid-cols-2 gap-3">
              <div data-testid="duration-control" className="control-panel rounded-sm p-4">
                <span className="font-mono text-[10px] tracking-[0.15em] uppercase text-[#8A8A93] block mb-2">DUREE</span>
                <Select value={String(duration)} onValueChange={(v) => setDuration(Number(v))}>
                  <SelectTrigger data-testid="duration-select" className="bg-[#09090B] border-[#27272A] text-white font-mono text-xs h-8">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent className="bg-[#121214] border-[#27272A]">
                    {DURATIONS.map((d) => <SelectItem key={d.value} value={String(d.value)} className="font-mono text-xs">{d.label}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
              <div data-testid="style-control" className="control-panel rounded-sm p-4">
                <span className="font-mono text-[10px] tracking-[0.15em] uppercase text-[#8A8A93] block mb-2">STYLE</span>
                <Select value={style} onValueChange={setStyle}>
                  <SelectTrigger data-testid="style-select" className="bg-[#09090B] border-[#27272A] text-white font-mono text-xs h-8">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent className="bg-[#121214] border-[#27272A]">
                    {STYLES.map((s) => <SelectItem key={s.id} value={s.id} className="font-mono text-xs">{s.label}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
            </div>

            {/* Key + Scale */}
            <div className="grid grid-cols-2 gap-3">
              <div data-testid="key-control" className="control-panel rounded-sm p-4">
                <span className="font-mono text-[10px] tracking-[0.15em] uppercase text-[#8A8A93] block mb-2">TONALITE</span>
                <Select value={musKey} onValueChange={setMusKey}>
                  <SelectTrigger data-testid="key-select" className="bg-[#09090B] border-[#27272A] text-white font-mono text-xs h-8">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent className="bg-[#121214] border-[#27272A]">
                    {KEYS.map((k) => <SelectItem key={k} value={k} className="font-mono text-xs">{k}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
              <div data-testid="scale-control" className="control-panel rounded-sm p-4">
                <span className="font-mono text-[10px] tracking-[0.15em] uppercase text-[#8A8A93] block mb-2">GAMME</span>
                <Select value={scale} onValueChange={setScale}>
                  <SelectTrigger data-testid="scale-select" className="bg-[#09090B] border-[#27272A] text-white font-mono text-xs h-8">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent className="bg-[#121214] border-[#27272A]">
                    {SCALE_OPTIONS.map((s) => <SelectItem key={s.id} value={s.id} className="font-mono text-xs">{s.label}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
            </div>

            {/* Buttons */}
            <div className="flex gap-3">
              <button data-testid="generate-button" onClick={handleGenerate} disabled={isGenerating}
                className={`generate-btn flex-1 rounded-sm py-3.5 font-mono text-xs font-bold tracking-[0.15em] uppercase text-white flex items-center justify-center gap-2 ${isGenerating ? "animate-pulse-glow" : ""}`}>
                {isGenerating ? (<><Loader2 className="w-4 h-4 animate-spin" /><span className="generating-indicator">GENERATION...</span></>) :
                  (<><Zap className="w-4 h-4" strokeWidth={2.5} />GENERER</>)}
              </button>
              <button data-testid="regenerate-button" onClick={handleGenerate} disabled={isGenerating || !currentBeat}
                className="w-12 bg-[#121214] border border-[#27272A] rounded-sm flex items-center justify-center hover:bg-[#1D1D21] disabled:opacity-40 transition-colors active:scale-[0.98]">
                <RefreshCw className="w-4 h-4 text-white" />
              </button>
            </div>
          </div>

          {/* RIGHT: Player + Structure + History */}
          <div className="lg:col-span-5 space-y-3">
            {/* Structure Preview */}
            <div className="control-panel rounded-sm p-4">
              <span className="font-mono text-[10px] tracking-[0.15em] uppercase text-[#8A8A93] block mb-2">STRUCTURE</span>
              {currentBeat?.structure ? <StructurePreview structure={currentBeat.structure} /> :
                <div className="h-8 bg-[#09090B] border border-[#27272A] rounded-sm flex items-center justify-center">
                  <span className="font-mono text-[9px] text-[#8A8A93]">GENERER UN BEAT POUR VOIR LA STRUCTURE</span>
                </div>}
            </div>

            {/* Player */}
            <div data-testid="player-panel" className="player-panel rounded-sm p-4">
              <div className="flex items-center justify-between mb-3">
                {currentBeat ? (
                  <div className="flex items-center gap-3">
                    <span className="font-mono text-[10px] tracking-[0.15em] uppercase text-[#F94144]">{currentBeat.style?.replace("_", " ")}</span>
                    <span className="font-mono text-[10px] text-[#8A8A93]">{currentBeat.bpm} BPM</span>
                    <span className="font-mono text-[10px] text-[#8A8A93]">{currentBeat.key} {currentBeat.scale}</span>
                  </div>
                ) : <span className="font-mono text-[10px] tracking-[0.15em] uppercase text-[#8A8A93]">PRET</span>}
                <span className="font-mono text-[10px] text-[#8A8A93]">
                  {currentBeat ? `${fmt(currentTime)} / ${fmt(audioDuration || currentBeat.duration)}` : "--:-- / --:--"}
                </span>
              </div>

              <div className="h-24 mb-3 bg-[#09090B] border border-[#27272A] rounded-sm overflow-hidden p-2">
                {isGenerating ? <LoadingWaveform /> : <WaveformDisplay data={currentBeat?.waveform_data} isPlaying={isPlaying} currentTime={currentTime} duration={audioDuration || currentBeat?.duration || 0} />}
              </div>

              <div className="h-1 bg-[#27272A] rounded-full mb-3 overflow-hidden">
                <div data-testid="progress-bar" className="h-full bg-[#F94144] transition-all duration-100" style={{ width: `${progress}%` }} />
              </div>

              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <button data-testid="play-button" onClick={handlePlay} disabled={!currentBeat}
                    className="w-9 h-9 bg-[#F94144] hover:bg-[#FF5A5D] disabled:opacity-40 rounded-sm flex items-center justify-center transition-colors active:scale-[0.98]">
                    {isPlaying ? <Pause className="w-4 h-4 text-white" /> : <Play className="w-4 h-4 text-white ml-0.5" />}
                  </button>
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <button data-testid="export-master-button" onClick={() => handleDownload("master")} disabled={!currentBeat}
                        className="w-9 h-9 bg-[#121214] border border-[#27272A] hover:bg-[#1D1D21] disabled:opacity-40 rounded-sm flex items-center justify-center transition-colors active:scale-[0.98]">
                        <Download className="w-4 h-4 text-white" />
                      </button>
                    </TooltipTrigger>
                    <TooltipContent className="bg-[#121214] border-[#27272A] text-white font-mono text-xs">Exporter Master WAV</TooltipContent>
                  </Tooltip>

                  {/* Stems dropdown */}
                  <div className="relative">
                    <button data-testid="stems-dropdown" onClick={() => setStemOpen(!stemOpen)} disabled={!currentBeat}
                      className="h-9 px-3 bg-[#121214] border border-[#27272A] hover:bg-[#1D1D21] disabled:opacity-40 rounded-sm flex items-center gap-1.5 transition-colors text-white font-mono text-[10px] uppercase tracking-wider">
                      STEMS <ChevronDown className="w-3 h-3" />
                    </button>
                    {stemOpen && currentBeat && (
                      <div className="absolute top-full left-0 mt-1 z-50 bg-[#121214] border border-[#27272A] rounded-sm py-1 min-w-[140px]">
                        {(currentBeat.stems || ["drums","melody","harmony","bass","fx"]).map((s) => (
                          <button key={s} data-testid={`stem-${s}`} onClick={() => { handleDownload(s); setStemOpen(false); }}
                            className="w-full text-left px-3 py-1.5 font-mono text-[10px] uppercase tracking-wider text-white hover:bg-[#1D1D21] transition-colors">
                            {s}
                          </button>
                        ))}
                        <hr className="border-[#27272A] my-1" />
                        <button data-testid="export-info" onClick={() => { handleDownloadInfo(); setStemOpen(false); }}
                          className="w-full text-left px-3 py-1.5 font-mono text-[10px] uppercase tracking-wider text-[#8A8A93] hover:bg-[#1D1D21] transition-colors">
                          INFO JSON
                        </button>
                      </div>
                    )}
                  </div>
                </div>
                {currentBeat && <span data-testid="current-filename" className="font-mono text-[9px] text-[#8A8A93] truncate max-w-[180px]">{currentBeat.filename}</span>}
              </div>
            </div>

            {/* History */}
            <div data-testid="history-panel" className="control-panel rounded-sm">
              <div className="flex items-center justify-between p-3 border-b border-[#27272A]">
                <span className="font-mono text-[10px] tracking-[0.15em] uppercase text-[#8A8A93]">HISTORIQUE</span>
                <span className="font-mono text-[9px] text-[#8A8A93]">{beats.length} beats</span>
              </div>
              <ScrollArea className="h-48">
                {beats.length === 0 ? (
                  <div className="flex items-center justify-center h-24">
                    <p className="font-mono text-xs text-[#8A8A93]">Aucun beat</p>
                  </div>
                ) : (
                  <div className="divide-y divide-[#27272A]">
                    {beats.map((b) => (
                      <div key={b.id} data-testid={`beat-row-${b.id}`} onClick={() => loadBeat(b)}
                        className={`history-row flex items-center justify-between px-3 py-2 cursor-pointer ${currentBeat?.id === b.id ? "bg-[#1D1D21]" : ""}`}>
                        <div className="flex items-center gap-3 min-w-0">
                          <div className={`w-1.5 h-1.5 rounded-full flex-shrink-0 ${currentBeat?.id === b.id ? "bg-[#F94144]" : "bg-[#27272A]"}`} />
                          <div className="min-w-0">
                            <p className="font-mono text-[10px] text-white truncate">{b.filename}</p>
                            <div className="flex items-center gap-2 mt-0.5">
                              <span className="font-mono text-[8px] text-[#F94144] uppercase">{b.style?.replace("_", " ")}</span>
                              <span className="font-mono text-[8px] text-[#8A8A93]">{b.bpm}bpm</span>
                              <span className="font-mono text-[8px] text-[#8A8A93]">{b.key}</span>
                            </div>
                          </div>
                        </div>
                        <button data-testid={`delete-beat-${b.id}`} onClick={(e) => { e.stopPropagation(); handleDelete(b.id); }}
                          className="w-6 h-6 hover:bg-[#27272A] rounded-sm flex items-center justify-center transition-colors flex-shrink-0">
                          <Trash2 className="w-3 h-3 text-[#8A8A93] hover:text-[#F94144]" />
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </ScrollArea>
            </div>
          </div>
        </div>

        <footer className="mt-6 text-center">
          <p className="font-mono text-[9px] text-[#8A8A93] tracking-[0.2em] uppercase">TRAP STUDIO PRO / BEATMAKER ENGINE</p>
        </footer>
      </div>
    </TooltipProvider>
  );
}
