import { useState, useEffect, useRef, useCallback } from "react";
import axios from "axios";
import { toast } from "sonner";
import { Slider } from "@/components/ui/slider";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";
import { Play, Pause, Download, Trash2, Zap, Upload, Music, Loader2, RefreshCw, FileAudio, X, ChevronDown, FolderOpen, Hash, Volume2, Sparkles, Shuffle, Crown, Drum, Piano, Waves, Mic } from "lucide-react";

// Desktop mode: if served from localhost (Electron), use relative API path
// Web mode: use the configured backend URL
const isDesktop = typeof window !== 'undefined' && (window.trapStudio?.isDesktop || window.location.hostname === 'localhost');
const API_BASE = isDesktop ? '' : (process.env.REACT_APP_BACKEND_URL || '');
const API = `${API_BASE}/api`;

const SAMPLE_CATS = [
  { cat: "MELODIQUES", items: [
    { id: "melody", label: "MELODY", req: false },
    { id: "counter_melody", label: "CTR MELODY", req: false },
    { id: "arp", label: "ARP", req: false },
    { id: "pad", label: "PAD", req: false },
    { id: "chords", label: "CHORDS", req: false },
  ]},
  { cat: "DRUMS", items: [
    { id: "kick", label: "KICK", req: true },
    { id: "snare", label: "SNARE", req: true },
    { id: "clap", label: "CLAP", req: false },
    { id: "hihat", label: "HI-HAT", req: true },
    { id: "openhat", label: "OPEN HAT", req: false },
    { id: "perc", label: "PERC", req: false },
  ]},
  { cat: "BASS & FX", items: [
    { id: "bass808", label: "808 BASS", req: false },
    { id: "fx", label: "FX", req: false },
  ]},
];

const STYLES = [
  { id: "dark_trap", label: "DARK TRAP" }, { id: "melodic_trap", label: "MELODIC" },
  { id: "aggressive_trap", label: "AGGRESSIVE" }, { id: "sad_piano_trap", label: "SAD PIANO" },
  { id: "drill", label: "DRILL" }, { id: "trap_classic", label: "CLASSIC" },
];
const PRESETS = [
  { id: "none", label: "AUCUN" },
  { id: "metro_boomin", label: "METRO BOOMIN" },
  { id: "travis_scott", label: "TRAVIS SCOTT" },
  { id: "lil_baby", label: "LIL BABY" },
  { id: "central_cee", label: "CENTRAL CEE" },
  { id: "southside", label: "SOUTHSIDE" },
];
const MOODS = [
  { id: "auto", label: "AUTO" },
  { id: "dark", label: "DARK" },
  { id: "sad", label: "SAD" },
  { id: "aggressive", label: "AGGRESSIVE" },
  { id: "melodic", label: "MELODIC" },
  { id: "drill", label: "DRILL" },
];
const KEYS = ["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"];
const SCALE_OPTS = [
  { id: "minor", label: "Minor" }, { id: "minor_pentatonic", label: "Pentatonic" },
  { id: "harmonic_minor", label: "Harmonic" }, { id: "phrygian", label: "Phrygian" },
];
const DURATIONS = [
  { value: 60, label: "1:00" }, { value: 120, label: "2:00" }, { value: 150, label: "2:30" },
  { value: 180, label: "3:00" }, { value: 210, label: "3:30" }, { value: 240, label: "4:00" },
];
const SEC_COLORS = { intro: "bg-[#27272A]", verse: "bg-[#4361EE]/60", chorus: "bg-[#F94144]/70", outro: "bg-[#27272A]" };

function SampleSlot({ type, label, required, isLoaded, count, onUpload, onDelete }) {
  const fileRef = useRef(null);
  const [dragOver, setDragOver] = useState(false);
  const handleDrop = (e) => { e.preventDefault(); setDragOver(false); const f = e.dataTransfer.files[0]; if (f?.name.toLowerCase().endsWith(".wav")) onUpload(type, f); else toast.error("WAV uniquement"); };
  return (
    <div data-testid={`sample-slot-${type}`} onDragOver={e => { e.preventDefault(); setDragOver(true); }} onDragLeave={() => setDragOver(false)} onDrop={handleDrop}
      onClick={() => fileRef.current?.click()}
      className={`relative rounded-sm border p-2 cursor-pointer transition-all duration-150 group ${isLoaded ? "border-[#10B981]/50 bg-[#10B981]/5" : dragOver ? "border-[#F94144] bg-[#F94144]/5" : "border-[#27272A] bg-[#121214] hover:border-[#3f3f46]"}`}>
      <input ref={fileRef} type="file" accept=".wav" className="hidden" onChange={e => { if (e.target.files[0]) onUpload(type, e.target.files[0]); }} />
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-1.5 min-w-0">
          <FileAudio className={`w-3 h-3 flex-shrink-0 ${isLoaded ? "text-[#10B981]" : "text-[#8A8A93]"}`} />
          <span className="font-mono text-[9px] tracking-wider uppercase text-white truncate">{label}</span>
          {count > 1 && <span className="font-mono text-[7px] bg-[#10B981]/20 text-[#10B981] px-1 rounded">{count}</span>}
        </div>
        {isLoaded ? <button data-testid={`del-sample-${type}`} onClick={e => { e.stopPropagation(); onDelete(type); }} className="opacity-0 group-hover:opacity-100"><X className="w-2.5 h-2.5 text-[#8A8A93] hover:text-[#F94144]" /></button>
          : <Upload className="w-2.5 h-2.5 text-[#8A8A93]" />}
      </div>
      {isLoaded && <p className="font-mono text-[7px] text-[#10B981] mt-0.5 truncate">{count > 1 ? `${count} samples` : "1 sample"}</p>}
      {!isLoaded && <p className="font-mono text-[6px] text-[#8A8A93]/40 mt-0.5">
        {["kick","snare","clap","hihat","openhat","perc","bass808","fx"].includes(type) ? "silence sans WAV" : "synth auto"}
      </p>}
    </div>
  );
}

function StructurePreview({ structure }) {
  if (!structure?.length) return null;
  const total = structure.reduce((s, [, b]) => s + b, 0);
  return (
    <div data-testid="structure-preview" className="flex gap-[2px] h-7 rounded-sm overflow-hidden">
      {structure.map(([sec, bars], i) => (
        <Tooltip key={i}><TooltipTrigger asChild>
          <div className={`${SEC_COLORS[sec] || "bg-[#27272A]"} flex items-center justify-center`} style={{ width: `${(bars / total) * 100}%` }}>
            <span className="font-mono text-[7px] uppercase tracking-wider text-white/80 truncate px-0.5">{sec}</span>
          </div>
        </TooltipTrigger><TooltipContent className="bg-[#121214] border-[#27272A] text-white font-mono text-xs">{sec.toUpperCase()} - {bars} bars</TooltipContent></Tooltip>
      ))}
    </div>
  );
}

function WaveformDisplay({ data, isPlaying, currentTime, duration }) {
  const count = data?.length || 0;
  const progress = duration > 0 ? currentTime / duration : 0;
  const activeBar = Math.floor(progress * count);
  if (!data || !count) return <div data-testid="waveform-empty" className="flex items-center justify-center h-full"><p className="font-mono text-xs tracking-[0.2em] uppercase text-[#8A8A93]">AUCUN BEAT</p></div>;
  return (
    <div data-testid="waveform-display" className="flex items-end gap-[1px] h-full px-1">
      {data.map((v, i) => <div key={i} className="waveform-bar flex-1 min-w-[1px] rounded-sm origin-bottom" style={{ height: `${Math.max(2, v * 100)}%`, backgroundColor: i <= activeBar ? "#F94144" : "#27272A" }} />)}
    </div>
  );
}

function StemMixer({ volumes, onChange }) {
  const STEMS = [
    { id: "drums", label: "DRUMS", c: "#F94144" }, { id: "melody", label: "MELODY", c: "#4361EE" },
    { id: "harmony", label: "HARMONY", c: "#10B981" }, { id: "bass", label: "BASS", c: "#F59E0B" }, { id: "fx", label: "FX", c: "#8B5CF6" },
  ];
  return (
    <div data-testid="stem-mixer" className="space-y-1.5">
      {STEMS.map(s => (
        <div key={s.id} className="flex items-center gap-2">
          <div className="w-1.5 h-1.5 rounded-full flex-shrink-0" style={{ backgroundColor: s.c }} />
          <span className="font-mono text-[8px] w-12 text-[#8A8A93] uppercase tracking-wider">{s.label}</span>
          <div className="flex-1 slider-custom"><Slider data-testid={`vol-${s.id}`} value={[Math.round(volumes[s.id] * 100)]} onValueChange={([v]) => onChange(s.id, v / 100)} max={100} step={1} /></div>
          <span className="font-mono text-[8px] w-6 text-right text-[#8A8A93]">{Math.round(volumes[s.id] * 100)}</span>
        </div>
      ))}
    </div>
  );
}

export default function BeatGenerator() {
  const [samples, setSamples] = useState({});
  const [sampleCounts, setSampleCounts] = useState({});
  const [bpm, setBpm] = useState(140);
  const [duration, setDuration] = useState(180);
  const [style, setStyle] = useState("dark_trap");
  const [musKey, setMusKey] = useState("C");
  const [scale, setScale] = useState("minor");
  const [seed, setSeed] = useState("");
  const [preset, setPreset] = useState("none");
  const [mood, setMood] = useState("auto");
  const [proMode, setProMode] = useState(false);
  const [impactMode, setImpactMode] = useState(false);
  const [signatureMode, setSignatureMode] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [currentBeat, setCurrentBeat] = useState(null);
  const [beats, setBeats] = useState([]);
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [audioDuration, setAudioDuration] = useState(0);
  const [progress, setProgress] = useState(0);
  const [stemOpen, setStemOpen] = useState(false);
  const [stemVolumes, setStemVolumes] = useState({ drums: .85, melody: .7, harmony: .5, bass: .9, fx: .4 });
  const [exportingFolder, setExportingFolder] = useState(false);
  const [multiBeats, setMultiBeats] = useState(null); // multi-gen results
  const [bestId, setBestId] = useState(null);
  const [isImproving, setIsImproving] = useState(false);
  const [isQualityMax, setIsQualityMax] = useState(false);
  const [isBeatmakerMode, setIsBeatmakerMode] = useState(false);
  const [isEliteMode, setIsEliteMode] = useState(false);
  const [qualityWorkflow, setQualityWorkflow] = useState(null);
  const [compatInfo, setCompatInfo] = useState(null);
  const [regenPart, setRegenPart] = useState(null); // which part is regenerating
  const [kits, setKits] = useState([]);
  const [kitName, setKitName] = useState("");
  const [autoDetectResult, setAutoDetectResult] = useState(null);
  const audioRef = useRef(null);
  const progressRef = useRef(null);

  const fetchSamples = useCallback(async () => {
    try {
      const r = await axios.get(`${API}/samples`);
      const m = {}; const c = {};
      r.data.forEach(s => { m[s.type] = s.loaded; c[s.type] = s.count || 0; });
      setSamples(m); setSampleCounts(c);
    } catch (e) {}
  }, []);
  const fetchBeats = useCallback(async () => { try { const r = await axios.get(`${API}/beats`); setBeats(r.data); } catch (e) {} }, []);
  const fetchKits = useCallback(async () => { try { const r = await axios.get(`${API}/kits`); setKits(r.data); } catch (e) {} }, []);
  useEffect(() => { fetchSamples(); fetchBeats(); fetchKits(); }, [fetchSamples, fetchBeats, fetchKits]);
  useEffect(() => { return () => { if (progressRef.current) clearInterval(progressRef.current); if (audioRef.current) audioRef.current.pause(); }; }, []);

  const handleSampleUpload = async (type, file) => {
    const fd = new FormData(); fd.append("file", file); fd.append("sample_type", type);
    try {
      const r = await axios.post(`${API}/samples/upload`, fd);
      toast.success(`${type.toUpperCase()} charge (${r.data.count || 1} samples)`);
      fetchSamples();
    } catch (e) { toast.error("Erreur upload"); }
  };
  const handleSampleDelete = async (type) => { try { await axios.delete(`${API}/samples/${type}`); fetchSamples(); } catch (e) {} };

  const handleAutoUpload = async (file) => {
    if (!file?.name?.toLowerCase().endsWith(".wav")) { toast.error("WAV uniquement"); return; }
    const fd = new FormData(); fd.append("file", file);
    try {
      const r = await axios.post(`${API}/samples/auto-upload`, fd);
      const d = r.data;
      setAutoDetectResult(d);
      if (d.confidence >= 70) {
        toast.success(`${d.type.toUpperCase()} detecte (${d.confidence}%)`);
      } else {
        toast(`${d.type.toUpperCase()} detecte (${d.confidence}%) — verifie le placement`, { duration: 5000 });
      }
      fetchSamples();
      setTimeout(() => setAutoDetectResult(null), 8000);
    } catch (e) { toast.error("Erreur auto-detection"); }
  };

  const handleSaveKit = async () => {
    const name = kitName.trim() || `Kit ${new Date().toLocaleDateString()}`;
    try {
      const r = await axios.post(`${API}/kits/save`, `name=${encodeURIComponent(name)}`, { headers: { "Content-Type": "application/x-www-form-urlencoded" } });
      toast.success(`Kit "${r.data.name}" sauvegarde (${r.data.sample_count} sons)`);
      setKitName(""); fetchKits();
    } catch (e) { toast.error("Erreur sauvegarde kit"); }
  };

  const handleLoadKit = async (kitId, name) => {
    try {
      await axios.post(`${API}/kits/${kitId}/load`);
      toast.success(`Kit "${name}" charge`);
      fetchSamples();
    } catch (e) { toast.error("Erreur chargement kit"); }
  };

  const handleDeleteKit = async (kitId) => {
    try { await axios.delete(`${API}/kits/${kitId}`); fetchKits(); } catch (e) {}
  };

  const startProgress = () => {
    if (progressRef.current) clearInterval(progressRef.current);
    progressRef.current = setInterval(() => { if (audioRef.current) { setCurrentTime(audioRef.current.currentTime); if (audioRef.current.duration) setProgress((audioRef.current.currentTime / audioRef.current.duration) * 100); } }, 50);
  };

  const handleGenerate = async () => {
    setIsGenerating(true); setProgress(0); setMultiBeats(null);
    if (audioRef.current) { audioRef.current.pause(); setIsPlaying(false); }
    try {
      const body = { bpm, duration, style, key: musKey, scale, mode: proMode ? "pro" : "standard" };
      if (seed) body.seed = parseInt(seed, 10) || undefined;
      if (preset && preset !== "none") body.preset = preset;
      if (mood && mood !== "auto") body.mood = mood;
      if (impactMode) body.impact = true;
      if (signatureMode) body.signature = true;
      const r = await axios.post(`${API}/beats/generate`, body, { timeout: 120000 });
      setCurrentBeat(r.data);
      const score = r.data.info?.score?.overall || 0;
      toast.success(`Beat genere ! Score: ${score}/100`);
      fetchBeats();
    } catch (e) { toast.error("Erreur generation"); }
    finally { setIsGenerating(false); }
  };

  const handleGenerateMulti = async () => {
    setIsGenerating(true); setProgress(0); setMultiBeats(null);
    if (audioRef.current) { audioRef.current.pause(); setIsPlaying(false); }
    try {
      const body = { bpm, duration: Math.min(duration, 120), style, key: musKey, scale, mode: proMode ? "pro" : "standard" };
      if (seed) body.seed = parseInt(seed, 10) || undefined;
      if (preset && preset !== "none") body.preset = preset;
      if (mood && mood !== "auto") body.mood = mood;
      if (impactMode) body.impact = true;
      if (signatureMode) body.signature = true;
      const r = await axios.post(`${API}/beats/generate-multi`, body, { timeout: 300000 });
      setMultiBeats(r.data.beats);
      setBestId(r.data.best_id);
      const bestBeat = r.data.beats.find(b => b.id === r.data.best_id) || r.data.beats[0];
      setCurrentBeat(bestBeat);
      toast.success(`3 beats generes ! Meilleur: ${bestBeat.info?.score?.overall || 0}/100`);
      fetchBeats();
    } catch (e) { toast.error("Erreur generation multiple"); }
    finally { setIsGenerating(false); }
  };

  const handleImprove = async () => {
    if (!currentBeat) return;
    setIsImproving(true);
    if (audioRef.current) { audioRef.current.pause(); setIsPlaying(false); }
    try {
      const r = await axios.post(`${API}/beats/${currentBeat.id}/improve`, {}, { timeout: 120000 });
      const oldScore = currentBeat.info?.score?.overall || 0;
      const newScore = r.data.info?.score?.overall || 0;
      setCurrentBeat(r.data);
      toast.success(`Beat ameliore ! ${oldScore} → ${newScore}/100`);
      fetchBeats();
    } catch (e) { toast.error("Erreur amelioration"); }
    finally { setIsImproving(false); }
  };

  const handleQualityMax = async () => {
    setIsQualityMax(true); setIsGenerating(true); setProgress(0); setMultiBeats(null); setQualityWorkflow(null); setCompatInfo(null);
    if (audioRef.current) { audioRef.current.pause(); setIsPlaying(false); }
    try {
      const body = { bpm, duration: Math.min(duration, 120), style, key: musKey, scale, mode: "pro" };
      if (seed) body.seed = parseInt(seed, 10) || undefined;
      if (preset && preset !== "none") body.preset = preset;
      if (mood && mood !== "auto") body.mood = mood;
      if (impactMode) body.impact = true;
      if (signatureMode) body.signature = true;
      const r = await axios.post(`${API}/beats/quality-max`, body, { timeout: 600000 });
      setCurrentBeat(r.data.beat);
      setQualityWorkflow(r.data.workflow);
      const score = r.data.beat.info?.score?.overall || 0;
      toast.success(`QUALITE MAX: ${score}/100 (${r.data.candidates_tested} testes, ${r.data.improvement_passes} ameliorations)`);
      fetchBeats();
    } catch (e) { toast.error("Erreur Qualite Max"); }
    finally { setIsQualityMax(false); setIsGenerating(false); }
  };

  const handleBeatmakerHumain = async () => {
    setIsBeatmakerMode(true); setIsGenerating(true); setProgress(0); setMultiBeats(null); setQualityWorkflow(null); setCompatInfo(null);
    if (audioRef.current) { audioRef.current.pause(); setIsPlaying(false); }
    try {
      const body = { bpm, duration: Math.min(duration, 120), style, key: musKey, scale, mode: "pro" };
      if (seed) body.seed = parseInt(seed, 10) || undefined;
      if (preset && preset !== "none") body.preset = preset;
      if (mood && mood !== "auto") body.mood = mood;
      if (impactMode) body.impact = true;
      if (signatureMode) body.signature = true;
      const r = await axios.post(`${API}/beats/beatmaker-humain`, body, { timeout: 600000 });
      setCurrentBeat(r.data.beat);
      setQualityWorkflow(r.data.workflow);
      setCompatInfo(r.data.compatibility);
      const score = r.data.beat.info?.score?.overall || 0;
      toast.success(`BEATMAKER HUMAIN: ${score}/100 | ${r.data.rejected} rejetes | ${r.data.improvement_passes} ameliorations`);
      fetchBeats();
    } catch (e) { toast.error("Erreur Mode Beatmaker"); }
    finally { setIsBeatmakerMode(false); setIsGenerating(false); }
  };

  const handleElite = async () => {
    setIsEliteMode(true); setIsGenerating(true); setProgress(0); setMultiBeats(null); setQualityWorkflow(null); setCompatInfo(null);
    if (audioRef.current) { audioRef.current.pause(); setIsPlaying(false); }
    try {
      const body = { bpm, duration: Math.min(duration, 120), style, key: musKey, scale, mode: "pro" };
      if (seed) body.seed = parseInt(seed, 10) || undefined;
      if (preset && preset !== "none") body.preset = preset;
      if (mood && mood !== "auto") body.mood = mood;
      if (impactMode) body.impact = true;
      body.signature = true;
      const r = await axios.post(`${API}/beats/elite`, body, { timeout: 900000 });
      setCurrentBeat(r.data.beat);
      setQualityWorkflow(r.data.workflow);
      setCompatInfo(r.data.compatibility);
      const score = r.data.beat.info?.score?.overall || 0;
      toast.success(`ELITE: ${score}/100 | Taste ${r.data.taste_score}/100 | ${r.data.total_generated} generes, ${r.data.total_rejected} rejetes`);
      fetchBeats();
    } catch (e) { toast.error("Erreur Mode Elite"); }
    finally { setIsEliteMode(false); setIsGenerating(false); }
  };

  const handleRegenPart = async (part) => {
    if (!currentBeat) return;
    setRegenPart(part);
    if (audioRef.current) { audioRef.current.pause(); setIsPlaying(false); }
    try {
      const r = await axios.post(`${API}/beats/${currentBeat.id}/regenerate-part`, { part }, { timeout: 120000 });
      const oldScore = currentBeat.info?.score?.overall || 0;
      const newScore = r.data.info?.score?.overall || 0;
      setCurrentBeat(r.data);
      toast.success(`${part.toUpperCase()} regenere ! ${oldScore} → ${newScore}/100`);
      fetchBeats();
    } catch (e) { toast.error(`Erreur regeneration ${part}`); }
    finally { setRegenPart(null); }
  };

  const handleVariation = async () => {
    if (!currentBeat) return;
    setIsGenerating(true);
    if (audioRef.current) { audioRef.current.pause(); setIsPlaying(false); }
    try {
      const r = await axios.post(`${API}/beats/${currentBeat.id}/variation`, {}, { timeout: 120000 });
      setCurrentBeat(r.data); toast.success("Variation generee !"); fetchBeats();
    } catch (e) { toast.error("Erreur variation"); }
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
    const a = document.createElement("a");
    if (type === "master") { a.href = `${API}/beats/${currentBeat.id}/audio`; a.download = currentBeat.filename; }
    else if (type === "midi") { a.href = `${API}/beats/${currentBeat.id}/midi`; a.download = `composition_${currentBeat.id.slice(0, 8)}.mid`; }
    else if (type === "info_txt") { a.href = `${API}/beats/${currentBeat.id}/info_txt`; a.download = `info_${currentBeat.id.slice(0, 8)}.txt`; }
    else if (type === "zip") { a.href = `${API}/beats/${currentBeat.id}/zip`; a.download = `BeatmakerKiller_${currentBeat.id.slice(0, 8)}.zip`; }
    else { a.href = `${API}/beats/${currentBeat.id}/stem/${type}`; a.download = `${type}_${currentBeat.id.slice(0, 8)}.wav`; }
    document.body.appendChild(a); a.click(); document.body.removeChild(a);
  };

  const handleExportToFolder = async () => {
    if (!currentBeat) return;
    if (!("showDirectoryPicker" in window)) { toast.error("Utilisez Chrome/Edge pour l'export dossier"); handleDownload("master"); return; }
    setExportingFolder(true);
    try {
      const dirHandle = await window.showDirectoryPicker({ startIn: "desktop", mode: "readwrite" });
      const projName = `BeatmakerKiller_${currentBeat.style}_${currentBeat.bpm}bpm_${currentBeat.id.slice(0, 8)}`;
      const projDir = await dirHandle.getDirectoryHandle(projName, { create: true });
      const writeFile = async (url, name) => { try { const res = await fetch(url); if (!res.ok) return; const blob = await res.blob(); const fh = await projDir.getFileHandle(name, { create: true }); const w = await fh.createWritable(); await w.write(blob); await w.close(); } catch (e) {} };
      await writeFile(`${API}/beats/${currentBeat.id}/audio`, currentBeat.filename);
      for (const stem of (currentBeat.stems || ["drums","melody","harmony","bass","fx"])) await writeFile(`${API}/beats/${currentBeat.id}/stem/${stem}`, `${stem}.wav`);
      await writeFile(`${API}/beats/${currentBeat.id}/midi`, "composition.mid");
      await writeFile(`${API}/beats/${currentBeat.id}/info_txt`, "info.txt");
      toast.success(`Exporte dans "${projName}" !`);
    } catch (e) { if (e.name !== "AbortError") toast.error("Erreur export"); }
    setExportingFolder(false);
  };

  const handleDelete = async (id) => {
    try { await axios.delete(`${API}/beats/${id}`); if (currentBeat?.id === id) { setCurrentBeat(null); if (audioRef.current) { audioRef.current.pause(); audioRef.current = null; } setIsPlaying(false); } fetchBeats(); } catch (e) {}
  };
  const loadBeat = (b) => { if (audioRef.current) { audioRef.current.pause(); audioRef.current = null; } setIsPlaying(false); setCurrentTime(0); setProgress(0); setCurrentBeat(b); };
  const fmt = (s) => `${Math.floor(s / 60)}:${Math.floor(s % 60).toString().padStart(2, "0")}`;

  return (
    <TooltipProvider>
      <div className="relative z-10 w-full max-w-7xl mx-auto px-4 md:px-6 py-5">
        <header data-testid="app-header" className="flex items-center justify-between mb-5">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 bg-[#F94144] rounded-sm flex items-center justify-center"><Zap className="w-5 h-5 text-white" strokeWidth={2.5} /></div>
            <div><h1 className="font-heading text-xl font-black tracking-tighter uppercase text-white">BEATMAKERKILLER</h1><p className="font-mono text-[9px] tracking-[0.2em] uppercase text-[#8A8A93]">AI PRODUCTION ENGINE</p></div>
          </div>
          <div className="flex items-center gap-3">
            <button data-testid="pro-mode-toggle" onClick={() => setProMode(!proMode)}
              className={`h-7 px-3 rounded-sm font-mono text-[9px] uppercase tracking-wider flex items-center gap-1.5 transition-all border ${proMode ? "bg-[#F59E0B]/15 border-[#F59E0B]/50 text-[#F59E0B]" : "bg-transparent border-[#27272A] text-[#8A8A93] hover:border-[#3f3f46]"}`}>
              <Crown className="w-3 h-3" /> {proMode ? "PRO ON" : "PRO"}
            </button>
            <button data-testid="impact-mode-toggle" onClick={() => setImpactMode(!impactMode)}
              className={`h-7 px-3 rounded-sm font-mono text-[9px] uppercase tracking-wider flex items-center gap-1.5 transition-all border ${impactMode ? "bg-[#F94144]/15 border-[#F94144]/50 text-[#F94144]" : "bg-transparent border-[#27272A] text-[#8A8A93] hover:border-[#3f3f46]"}`}>
              <Zap className="w-3 h-3" /> {impactMode ? "IMPACT ON" : "IMPACT"}
            </button>
            <button data-testid="signature-mode-toggle" onClick={() => setSignatureMode(!signatureMode)}
              className={`h-7 px-3 rounded-sm font-mono text-[9px] uppercase tracking-wider flex items-center gap-1.5 transition-all border ${signatureMode ? "bg-[#8B5CF6]/15 border-[#8B5CF6]/50 text-[#8B5CF6]" : "bg-transparent border-[#27272A] text-[#8A8A93] hover:border-[#3f3f46]"}`}>
              <Sparkles className="w-3 h-3" /> {signatureMode ? "SIGNATURE ON" : "SIGNATURE"}
            </button>
            <span className="font-mono text-xs text-[#8A8A93]">v5.0</span>
          </div>
        </header>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-3">
          {/* LEFT: Samples + Auto-detect + Kits */}
          <div className="lg:col-span-3 space-y-3">
            {/* Auto-drop zone */}
            <div data-testid="auto-drop-zone"
              onDragOver={e => { e.preventDefault(); e.currentTarget.classList.add("border-[#F94144]","bg-[#F94144]/5"); }}
              onDragLeave={e => { e.currentTarget.classList.remove("border-[#F94144]","bg-[#F94144]/5"); }}
              onDrop={e => { e.preventDefault(); e.currentTarget.classList.remove("border-[#F94144]","bg-[#F94144]/5"); const f = e.dataTransfer.files[0]; if (f) handleAutoUpload(f); }}
              className="border-2 border-dashed border-[#27272A] rounded-sm p-3 text-center cursor-pointer transition-all hover:border-[#3f3f46]"
              onClick={() => { const inp = document.createElement("input"); inp.type = "file"; inp.accept = ".wav"; inp.onchange = e => { if (e.target.files[0]) handleAutoUpload(e.target.files[0]); }; inp.click(); }}>
              <Upload className="w-5 h-5 text-[#8A8A93] mx-auto mb-1" />
              <p className="font-mono text-[9px] text-white uppercase tracking-wider">DROP WAV ICI</p>
              <p className="font-mono text-[7px] text-[#8A8A93]">Auto-detection intelligente</p>
            </div>

            {/* Auto-detect result */}
            {autoDetectResult && (
              <div data-testid="auto-detect-result" className="control-panel rounded-sm p-2.5 border-[#10B981]/30">
                <p className="font-mono text-[8px] text-[#10B981] uppercase tracking-wider mb-1">DETECTE</p>
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[10px] text-white font-bold">{autoDetectResult.type?.toUpperCase()}</span>
                  <span className={`font-mono text-[10px] font-bold ${autoDetectResult.confidence >= 70 ? "text-[#10B981]" : "text-[#F59E0B]"}`}>{autoDetectResult.confidence}%</span>
                </div>
                {autoDetectResult.confidence < 70 && (
                  <p className="font-mono text-[7px] text-[#F59E0B] mt-1">Confiance faible — verifie le placement</p>
                )}
              </div>
            )}

            <div className="control-panel rounded-sm p-3">
              <div className="flex items-center gap-2 mb-2"><Music className="w-3 h-3 text-[#8A8A93]" /><span className="font-mono text-[10px] tracking-[0.15em] uppercase text-[#8A8A93]">MES SONS</span></div>
              {SAMPLE_CATS.map(cat => (
                <div key={cat.cat} className="mb-2">
                  <p className="font-mono text-[8px] text-[#F94144] tracking-wider uppercase mb-1">{cat.cat}</p>
                  <div className="grid grid-cols-2 gap-1.5">
                    {cat.items.map(st => <SampleSlot key={st.id} type={st.id} label={st.label} required={st.req} isLoaded={!!samples[st.id]} count={sampleCounts[st.id] || 0} onUpload={handleSampleUpload} onDelete={handleSampleDelete} />)}
                  </div>
                </div>
              ))}
              <p className="font-mono text-[7px] text-[#8A8A93] mt-2">Importe tes WAV ou utilise l'auto-detection.</p>
            </div>

            {/* KITS */}
            <div data-testid="kits-panel" className="control-panel rounded-sm p-3">
              <div className="flex items-center gap-2 mb-2"><FolderOpen className="w-3 h-3 text-[#F59E0B]" /><span className="font-mono text-[9px] tracking-wider uppercase text-[#F59E0B]">KITS</span></div>
              <div className="flex gap-1 mb-2">
                <input data-testid="kit-name-input" type="text" value={kitName} onChange={e => setKitName(e.target.value)} placeholder="Nom du kit..."
                  className="flex-1 bg-[#09090B] border border-[#27272A] rounded-sm px-2 py-1 font-mono text-[9px] text-white placeholder:text-[#8A8A93]/40 focus:border-[#F59E0B] outline-none" />
                <button data-testid="save-kit-btn" onClick={handleSaveKit} className="px-2 py-1 bg-[#F59E0B]/15 border border-[#F59E0B]/30 rounded-sm font-mono text-[8px] text-[#F59E0B] uppercase hover:bg-[#F59E0B]/25 transition-colors">SAVE</button>
              </div>
              {kits.length === 0 ? <p className="font-mono text-[7px] text-[#8A8A93]">Aucun kit sauvegarde</p> : (
                <div className="space-y-1 max-h-24 overflow-y-auto">
                  {kits.map(k => (
                    <div key={k.id} className="flex items-center justify-between group">
                      <button data-testid={`load-kit-${k.id}`} onClick={() => handleLoadKit(k.id, k.name)}
                        className="flex-1 text-left font-mono text-[8px] text-white hover:text-[#F59E0B] truncate transition-colors">{k.name} <span className="text-[#8A8A93]">({k.sample_count})</span></button>
                      <button onClick={() => handleDeleteKit(k.id)} className="opacity-0 group-hover:opacity-100 transition-opacity"><X className="w-2.5 h-2.5 text-[#8A8A93] hover:text-[#F94144]" /></button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* MIDDLE: Controls */}
          <div className="lg:col-span-4 space-y-3">
            {/* TYPE BEAT PRESET */}
            <div data-testid="preset-control" className="control-panel rounded-sm p-3 border-[#F59E0B]/20">
              <div className="flex items-center gap-2 mb-1.5"><Sparkles className="w-3 h-3 text-[#F59E0B]" /><span className="font-mono text-[9px] tracking-wider uppercase text-[#F59E0B]">TYPE BEAT</span></div>
              <Select value={preset} onValueChange={setPreset}>
                <SelectTrigger data-testid="preset-select" className="bg-[#09090B] border-[#27272A] text-white font-mono text-xs h-8"><SelectValue placeholder="Choisir un artiste..." /></SelectTrigger>
                <SelectContent className="bg-[#121214] border-[#27272A]">
                  {PRESETS.map(p => <SelectItem key={p.id} value={p.id} className="font-mono text-xs">{p.label}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>

            {/* MOOD */}
            <div data-testid="mood-control" className="control-panel rounded-sm p-3 border-[#8B5CF6]/20">
              <div className="flex items-center gap-2 mb-1.5"><Music className="w-3 h-3 text-[#8B5CF6]" /><span className="font-mono text-[9px] tracking-wider uppercase text-[#8B5CF6]">MOOD</span></div>
              <div className="flex gap-1 flex-wrap">
                {MOODS.map(m => (
                  <button key={m.id} data-testid={`mood-${m.id}`} onClick={() => setMood(m.id)}
                    className={`px-2 py-1 rounded-sm font-mono text-[8px] uppercase tracking-wider transition-all border ${mood === m.id ? "bg-[#8B5CF6]/20 border-[#8B5CF6]/50 text-[#8B5CF6]" : "bg-transparent border-[#27272A] text-[#8A8A93] hover:border-[#3f3f46]"}`}>
                    {m.label}
                  </button>
                ))}
              </div>
            </div>

            <div data-testid="bpm-control" className="control-panel rounded-sm p-3">
              <div className="flex items-center justify-between mb-2">
                <span className="font-mono text-xs tracking-[0.2em] uppercase text-[#8A8A93]">BPM</span>
                <span data-testid="bpm-value" className="font-mono text-2xl font-medium text-white">{bpm}</span>
              </div>
              <div className="slider-custom"><Slider data-testid="bpm-slider" value={[bpm]} onValueChange={v => setBpm(v[0])} min={60} max={200} step={1} /></div>
              <div className="flex justify-between mt-1"><span className="font-mono text-[9px] text-[#8A8A93]">60</span><span className="font-mono text-[9px] text-[#8A8A93]">200</span></div>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div className="control-panel rounded-sm p-2.5">
                <span className="font-mono text-[8px] tracking-wider uppercase text-[#8A8A93] block mb-1">DUREE</span>
                <Select value={String(duration)} onValueChange={v => setDuration(Number(v))}>
                  <SelectTrigger data-testid="duration-select" className="bg-[#09090B] border-[#27272A] text-white font-mono text-xs h-7"><SelectValue /></SelectTrigger>
                  <SelectContent className="bg-[#121214] border-[#27272A]">{DURATIONS.map(d => <SelectItem key={d.value} value={String(d.value)} className="font-mono text-xs">{d.label}</SelectItem>)}</SelectContent>
                </Select>
              </div>
              <div className="control-panel rounded-sm p-2.5">
                <span className="font-mono text-[8px] tracking-wider uppercase text-[#8A8A93] block mb-1">STYLE</span>
                <Select value={style} onValueChange={setStyle}>
                  <SelectTrigger data-testid="style-select" className="bg-[#09090B] border-[#27272A] text-white font-mono text-xs h-7"><SelectValue /></SelectTrigger>
                  <SelectContent className="bg-[#121214] border-[#27272A]">{STYLES.map(s => <SelectItem key={s.id} value={s.id} className="font-mono text-xs">{s.label}</SelectItem>)}</SelectContent>
                </Select>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div className="control-panel rounded-sm p-2.5">
                <span className="font-mono text-[8px] tracking-wider uppercase text-[#8A8A93] block mb-1">TONALITE</span>
                <Select value={musKey} onValueChange={setMusKey}>
                  <SelectTrigger data-testid="key-select" className="bg-[#09090B] border-[#27272A] text-white font-mono text-xs h-7"><SelectValue /></SelectTrigger>
                  <SelectContent className="bg-[#121214] border-[#27272A]">{KEYS.map(k => <SelectItem key={k} value={k} className="font-mono text-xs">{k}</SelectItem>)}</SelectContent>
                </Select>
              </div>
              <div className="control-panel rounded-sm p-2.5">
                <span className="font-mono text-[8px] tracking-wider uppercase text-[#8A8A93] block mb-1">GAMME</span>
                <Select value={scale} onValueChange={setScale}>
                  <SelectTrigger data-testid="scale-select" className="bg-[#09090B] border-[#27272A] text-white font-mono text-xs h-7"><SelectValue /></SelectTrigger>
                  <SelectContent className="bg-[#121214] border-[#27272A]">{SCALE_OPTS.map(s => <SelectItem key={s.id} value={s.id} className="font-mono text-xs">{s.label}</SelectItem>)}</SelectContent>
                </Select>
              </div>
            </div>
            <div className="control-panel rounded-sm p-2.5">
              <div className="flex items-center gap-2 mb-1"><Hash className="w-3 h-3 text-[#8A8A93]" /><span className="font-mono text-[8px] tracking-wider uppercase text-[#8A8A93]">SEED</span></div>
              <input data-testid="seed-input" type="number" value={seed} onChange={e => setSeed(e.target.value)} placeholder="Aleatoire"
                className="w-full bg-[#09090B] border border-[#27272A] rounded-sm px-2 py-1 font-mono text-xs text-white placeholder:text-[#8A8A93]/50 focus:border-[#F94144] outline-none" />
            </div>
            {/* ACTION BUTTONS */}
            <div className="flex gap-2">
              <button data-testid="generate-button" onClick={handleGenerate} disabled={isGenerating || isImproving}
                className={`flex-1 generate-btn rounded-sm py-3 font-mono text-xs font-bold tracking-[0.15em] uppercase text-white flex items-center justify-center gap-2 ${isGenerating ? "animate-pulse-glow" : ""}`}>
                {isGenerating ? <><Loader2 className="w-4 h-4 animate-spin" /><span className="generating-indicator">GENERATION...</span></> : <><Zap className="w-4 h-4" strokeWidth={2.5} />GENERER</>}
              </button>
              <Tooltip><TooltipTrigger asChild>
                <button data-testid="generate-multi-button" onClick={handleGenerateMulti} disabled={isGenerating || isImproving}
                  className="w-10 bg-[#4361EE]/15 border border-[#4361EE]/30 rounded-sm flex items-center justify-center hover:bg-[#4361EE]/25 disabled:opacity-40 transition-colors active:scale-[0.98]">
                  <span className="font-mono text-xs font-bold text-[#4361EE]">x3</span>
                </button>
              </TooltipTrigger><TooltipContent className="bg-[#121214] border-[#27272A] text-white font-mono text-xs">Generer 3 beats, garder le meilleur</TooltipContent></Tooltip>
            </div>
            {/* QUALITE MAX */}
            <button data-testid="quality-max-button" onClick={handleQualityMax} disabled={isGenerating || isImproving || isQualityMax}
              className={`w-full h-10 rounded-sm font-mono text-[10px] font-bold uppercase tracking-wider flex items-center justify-center gap-2 transition-all border active:scale-[0.98] ${isQualityMax ? "animate-pulse bg-[#F59E0B]/20 border-[#F59E0B]/50 text-[#F59E0B]" : "bg-[#F59E0B]/10 border-[#F59E0B]/30 text-[#F59E0B] hover:bg-[#F59E0B]/20 disabled:opacity-40"}`}>
              {isQualityMax ? <><Loader2 className="w-4 h-4 animate-spin" />ANALYSE EN COURS...</> : <><Crown className="w-4 h-4" />QUALITE MAX</>}
            </button>
            {/* BEATMAKER HUMAIN */}
            <button data-testid="beatmaker-humain-button" onClick={handleBeatmakerHumain} disabled={isGenerating || isImproving || isBeatmakerMode}
              className={`w-full h-12 rounded-sm font-mono text-[11px] font-black uppercase tracking-wider flex items-center justify-center gap-2 transition-all border active:scale-[0.98] ${isBeatmakerMode ? "animate-pulse bg-[#F94144]/20 border-[#F94144]/50 text-[#F94144]" : "bg-gradient-to-r from-[#F94144]/15 to-[#F59E0B]/15 border-[#F94144]/40 text-white hover:border-[#F94144]/60 disabled:opacity-40"}`}>
              {isBeatmakerMode ? <><Loader2 className="w-4 h-4 animate-spin" />BEATMAKER EN ACTION...</> : <><Zap className="w-4 h-4 text-[#F94144]" />MODE BEATMAKER HUMAIN</>}
            </button>
            {/* ELITE */}
            <button data-testid="elite-button" onClick={handleElite} disabled={isGenerating || isImproving || isEliteMode}
              className={`w-full h-12 rounded-sm font-mono text-[11px] font-black uppercase tracking-wider flex items-center justify-center gap-2 transition-all border active:scale-[0.98] ${isEliteMode ? "animate-pulse bg-[#F59E0B]/20 border-[#F59E0B] text-[#F59E0B]" : "bg-gradient-to-r from-[#F59E0B]/10 via-[#F94144]/10 to-[#8B5CF6]/10 border-[#F59E0B]/40 text-[#F59E0B] hover:border-[#F59E0B]/60 disabled:opacity-40"}`}>
              {isEliteMode ? <><Loader2 className="w-4 h-4 animate-spin" />ELITE EN COURS (2-4 min)...</> : <><Crown className="w-4 h-4" />MODE ELITE</>}
            </button>
            <div className="flex gap-2">
              <Tooltip><TooltipTrigger asChild>
                <button data-testid="improve-button" onClick={handleImprove} disabled={isGenerating || isImproving || !currentBeat}
                  className={`flex-1 h-9 bg-[#10B981]/15 border border-[#10B981]/30 rounded-sm flex items-center justify-center gap-1.5 hover:bg-[#10B981]/25 disabled:opacity-40 transition-colors font-mono text-[9px] uppercase tracking-wider text-[#10B981] active:scale-[0.98] ${isImproving ? "animate-pulse" : ""}`}>
                  {isImproving ? <Loader2 className="w-3 h-3 animate-spin" /> : <Sparkles className="w-3 h-3" />} AMELIORER IA
                </button>
              </TooltipTrigger><TooltipContent className="bg-[#121214] border-[#27272A] text-white font-mono text-xs">L'IA analyse et ameliore le beat</TooltipContent></Tooltip>
              <Tooltip><TooltipTrigger asChild>
                <button data-testid="variation-button" onClick={handleVariation} disabled={isGenerating || isImproving || !currentBeat}
                  className="w-10 bg-[#121214] border border-[#27272A] rounded-sm flex items-center justify-center hover:bg-[#1D1D21] disabled:opacity-40 transition-colors active:scale-[0.98]">
                  <Shuffle className="w-4 h-4 text-white" />
                </button>
              </TooltipTrigger><TooltipContent className="bg-[#121214] border-[#27272A] text-white font-mono text-xs">Variation</TooltipContent></Tooltip>
              <Tooltip><TooltipTrigger asChild>
                <button data-testid="regenerate-button" onClick={handleGenerate} disabled={isGenerating || isImproving || !currentBeat}
                  className="w-10 bg-[#121214] border border-[#27272A] rounded-sm flex items-center justify-center hover:bg-[#1D1D21] disabled:opacity-40 transition-colors active:scale-[0.98]">
                  <RefreshCw className="w-4 h-4 text-white" />
                </button>
              </TooltipTrigger><TooltipContent className="bg-[#121214] border-[#27272A] text-white font-mono text-xs">Regenerer</TooltipContent></Tooltip>
            </div>
          </div>

          {/* RIGHT: Player + Score + Mixer + History */}
          <div className="lg:col-span-5 space-y-3">
            {/* Multi-beat selector */}
            {multiBeats && multiBeats.length > 1 && (
              <div data-testid="multi-selector" className="control-panel rounded-sm p-3">
                <span className="font-mono text-[9px] tracking-wider uppercase text-[#4361EE] block mb-2">CHOISIR LE MEILLEUR BEAT</span>
                <div className="flex gap-2">
                  {multiBeats.map((b, i) => {
                    const score = b.info?.score?.overall || 0;
                    const isBest = b.id === bestId;
                    const isSelected = b.id === currentBeat?.id;
                    return (
                      <button key={b.id} data-testid={`multi-beat-${i}`} onClick={() => loadBeat(b)}
                        className={`flex-1 rounded-sm p-2 border transition-all ${isSelected ? "border-[#F94144] bg-[#F94144]/10" : isBest ? "border-[#10B981]/50 bg-[#10B981]/5" : "border-[#27272A] bg-[#121214] hover:border-[#3f3f46]"}`}>
                        <div className="flex items-center justify-between mb-1">
                          <span className="font-mono text-[8px] text-white">#{i + 1}</span>
                          {isBest && <span className="font-mono text-[7px] text-[#10B981] bg-[#10B981]/10 px-1 rounded">BEST</span>}
                        </div>
                        <div className="font-mono text-lg font-bold text-white">{score}</div>
                        <div className="font-mono text-[7px] text-[#8A8A93]">/ 100</div>
                      </button>
                    );
                  })}
                </div>
              </div>
            )}

            {/* Score display */}
            {currentBeat?.info?.score && (
              <div data-testid="score-panel" className="control-panel rounded-sm p-3">
                <div className="flex items-center justify-between mb-2">
                  <span className="font-mono text-[9px] tracking-wider uppercase text-[#8A8A93]">SCORE QUALITE</span>
                  <span className="font-mono text-xl font-bold text-white">{currentBeat.info.score.overall}<span className="text-[#8A8A93] text-xs">/100</span></span>
                </div>
                <div className="grid grid-cols-3 gap-x-3 gap-y-1">
                  {[
                    {k:"groove",l:"Groove",c:"#4361EE"},{k:"bounce",l:"Bounce",c:"#F94144"},{k:"energy",l:"Energie",c:"#F59E0B"},
                    {k:"musicality",l:"Musicalite",c:"#8B5CF6"},{k:"variety",l:"Variete",c:"#10B981"},{k:"structure",l:"Structure",c:"#EC4899"},
                    {k:"density",l:"Densite",c:"#6366F1"},{k:"balance",l:"Balance",c:"#14B8A6"},{k:"credibility",l:"Credibilite",c:"#F97316"},
                  ].map(({k,l,c}) => (
                    <div key={k} className="text-center">
                      <div className="h-1 bg-[#27272A] rounded-full overflow-hidden mb-1">
                        <div className="h-full rounded-full transition-all" style={{width:`${currentBeat.info.score[k] || 0}%`, backgroundColor: c}} />
                      </div>
                      <span className="font-mono text-[7px] text-[#8A8A93]">{l}</span>
                      <span className="font-mono text-[8px] text-white block">{currentBeat.info.score[k] || 0}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Quality Max / Beatmaker workflow */}
            {qualityWorkflow && (
              <div data-testid="quality-workflow" className="control-panel rounded-sm p-3">
                <span className="font-mono text-[9px] tracking-wider uppercase text-[#F59E0B] block mb-2">WORKFLOW IA</span>
                <div className="space-y-0.5 max-h-40 overflow-y-auto">
                  {qualityWorkflow.map((step, i) => (
                    <p key={i} className={`font-mono text-[7px] ${step.startsWith('PHASE') ? 'text-[#F59E0B] font-bold' : step.includes('RESULTAT') ? 'text-[#10B981] font-bold text-[8px]' : step.includes('REJETE') ? 'text-[#F94144]' : step.includes('VALIDE') ? 'text-[#10B981]' : 'text-[#8A8A93]'}`}>{step}</p>
                  ))}
                </div>
              </div>
            )}

            {/* Compatibility */}
            {compatInfo && (
              <div data-testid="compat-panel" className="control-panel rounded-sm p-3">
                <div className="flex items-center justify-between mb-2">
                  <span className="font-mono text-[9px] tracking-wider uppercase text-[#4361EE]">COMPATIBILITE COUCHES</span>
                  <span className={`font-mono text-[10px] font-bold ${compatInfo.compatibility >= 70 ? 'text-[#10B981]' : compatInfo.compatibility >= 50 ? 'text-[#F59E0B]' : 'text-[#F94144]'}`}>{compatInfo.compatibility}/100</span>
                </div>
                {compatInfo.bonuses?.map((b, i) => (
                  <p key={`b${i}`} className="font-mono text-[7px] text-[#10B981]">+ {b}</p>
                ))}
                {compatInfo.issues?.map((iss, i) => (
                  <p key={`i${i}`} className="font-mono text-[7px] text-[#F94144]">- {iss}</p>
                ))}
              </div>
            )}

            {/* Partial regeneration */}
            {currentBeat && (
              <div data-testid="regen-panel" className="control-panel rounded-sm p-3">
                <span className="font-mono text-[9px] tracking-wider uppercase text-[#8A8A93] block mb-2">REGENERER UNE PARTIE</span>
                <div className="flex gap-1.5 flex-wrap">
                  {[
                    { id: "drums", label: "DRUMS", icon: Drum, c: "#F94144" },
                    { id: "melody", label: "MELODIE", icon: Piano, c: "#4361EE" },
                    { id: "bass", label: "808", icon: Waves, c: "#F59E0B" },
                    { id: "harmony", label: "HARMONIE", icon: Mic, c: "#10B981" },
                    { id: "fx", label: "FX", icon: Sparkles, c: "#8B5CF6" },
                  ].map(({ id, label, icon: Icon, c }) => (
                    <button key={id} data-testid={`regen-${id}`}
                      onClick={() => handleRegenPart(id)}
                      disabled={isGenerating || isImproving || !!regenPart}
                      className={`flex-1 min-w-[60px] h-8 rounded-sm border flex items-center justify-center gap-1 transition-all font-mono text-[8px] uppercase tracking-wider active:scale-[0.98] ${regenPart === id ? "animate-pulse" : ""}`}
                      style={{
                        borderColor: `${c}40`,
                        backgroundColor: regenPart === id ? `${c}20` : `${c}08`,
                        color: c,
                      }}>
                      {regenPart === id ? <Loader2 className="w-3 h-3 animate-spin" /> : <Icon className="w-3 h-3" />}
                      {label}
                    </button>
                  ))}
                </div>
              </div>
            )}

            <div className="control-panel rounded-sm p-3">
              <span className="font-mono text-[9px] tracking-wider uppercase text-[#8A8A93] block mb-1.5">STRUCTURE</span>
              {currentBeat?.structure ? <StructurePreview structure={currentBeat.structure} /> :
                <div className="h-7 bg-[#09090B] border border-[#27272A] rounded-sm flex items-center justify-center"><span className="font-mono text-[8px] text-[#8A8A93]">GENERER UN BEAT</span></div>}
            </div>

            <div data-testid="player-panel" className="player-panel rounded-sm p-3">
              <div className="flex items-center justify-between mb-2">
                {currentBeat ? (
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-mono text-[9px] tracking-wider uppercase text-[#F94144]">{currentBeat.style?.replace("_", " ")}</span>
                    <span className="font-mono text-[9px] text-[#8A8A93]">{currentBeat.bpm}bpm</span>
                    <span className="font-mono text-[9px] text-[#8A8A93]">{currentBeat.key} {currentBeat.scale}</span>
                    {currentBeat.info?.ai_enhanced && <span className="font-mono text-[7px] text-[#4361EE] bg-[#4361EE]/10 px-1 py-0.5 rounded-sm">AI</span>}
                    {currentBeat.info?.mode === "pro" && <span className="font-mono text-[7px] text-[#F59E0B] bg-[#F59E0B]/10 px-1 py-0.5 rounded-sm">PRO</span>}
                    {currentBeat.info?.preset && <span className="font-mono text-[7px] text-[#10B981] bg-[#10B981]/10 px-1 py-0.5 rounded-sm">{currentBeat.info.preset.replace("_"," ").toUpperCase()}</span>}
                    {currentBeat.info?.mood && <span className="font-mono text-[7px] text-[#8B5CF6] bg-[#8B5CF6]/10 px-1 py-0.5 rounded-sm">{currentBeat.info.mood.toUpperCase()}</span>}
                  </div>
                ) : <span className="font-mono text-[9px] tracking-wider uppercase text-[#8A8A93]">PRET</span>}
                <span className="font-mono text-[9px] text-[#8A8A93]">{currentBeat ? `${fmt(currentTime)} / ${fmt(audioDuration || currentBeat.duration)}` : "--:--"}</span>
              </div>
              <div className="h-20 mb-2 bg-[#09090B] border border-[#27272A] rounded-sm overflow-hidden p-1.5">
                {isGenerating ? <div className="flex items-end justify-center gap-1 h-full">{Array.from({ length: 12 }).map((_, i) => <div key={i} className="loading-bar w-1.5 bg-[#F94144] rounded-sm origin-bottom" style={{ height: "60%", animationDelay: `${i * .08}s` }} />)}</div>
                  : <WaveformDisplay data={currentBeat?.waveform_data} isPlaying={isPlaying} currentTime={currentTime} duration={audioDuration || currentBeat?.duration || 0} />}
              </div>
              <div className="h-1 bg-[#27272A] rounded-full mb-2 overflow-hidden"><div data-testid="progress-bar" className="h-full bg-[#F94144] transition-all duration-100" style={{ width: `${progress}%` }} /></div>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-1.5">
                  <button data-testid="play-button" onClick={handlePlay} disabled={!currentBeat} className="w-8 h-8 bg-[#F94144] hover:bg-[#FF5A5D] disabled:opacity-40 rounded-sm flex items-center justify-center transition-colors active:scale-[0.98]">
                    {isPlaying ? <Pause className="w-3.5 h-3.5 text-white" /> : <Play className="w-3.5 h-3.5 text-white ml-0.5" />}
                  </button>
                  <button data-testid="export-master-button" onClick={() => handleDownload("master")} disabled={!currentBeat} className="w-8 h-8 bg-[#121214] border border-[#27272A] hover:bg-[#1D1D21] disabled:opacity-40 rounded-sm flex items-center justify-center transition-colors"><Download className="w-3.5 h-3.5 text-white" /></button>
                  <button data-testid="export-folder-button" onClick={handleExportToFolder} disabled={!currentBeat || exportingFolder} className="h-8 px-2 bg-[#121214] border border-[#27272A] hover:bg-[#1D1D21] disabled:opacity-40 rounded-sm flex items-center gap-1 transition-colors font-mono text-[8px] uppercase tracking-wider text-white">
                    {exportingFolder ? <Loader2 className="w-3 h-3 animate-spin" /> : <FolderOpen className="w-3 h-3" />}DOSSIER
                  </button>
                  <div className="relative">
                    <button data-testid="stems-dropdown" onClick={() => setStemOpen(!stemOpen)} disabled={!currentBeat} className="h-8 px-2 bg-[#121214] border border-[#27272A] hover:bg-[#1D1D21] disabled:opacity-40 rounded-sm flex items-center gap-1 transition-colors text-white font-mono text-[8px] uppercase tracking-wider">
                      STEMS <ChevronDown className="w-3 h-3" />
                    </button>
                    {stemOpen && currentBeat && (
                      <div className="absolute top-full left-0 mt-1 z-50 bg-[#121214] border border-[#27272A] rounded-sm py-1 min-w-[120px]">
                        {(currentBeat.stems || ["drums","melody","harmony","bass","fx"]).map(s => (
                          <button key={s} data-testid={`stem-${s}`} onClick={() => { handleDownload(s); setStemOpen(false); }} className="w-full text-left px-3 py-1 font-mono text-[9px] uppercase tracking-wider text-white hover:bg-[#1D1D21]">{s}</button>
                        ))}
                        <hr className="border-[#27272A] my-1" />
                        <button onClick={() => { handleDownload("midi"); setStemOpen(false); }} className="w-full text-left px-3 py-1 font-mono text-[9px] uppercase tracking-wider text-[#4361EE] hover:bg-[#1D1D21]">MIDI 10-TRACK</button>
                        <button onClick={() => { handleDownload("info_txt"); setStemOpen(false); }} className="w-full text-left px-3 py-1 font-mono text-[9px] uppercase tracking-wider text-[#8A8A93] hover:bg-[#1D1D21]">INFO TXT</button>
                        <hr className="border-[#27272A] my-1" />
                        <button data-testid="export-zip" onClick={() => { handleDownload("zip"); setStemOpen(false); }} className="w-full text-left px-3 py-1 font-mono text-[9px] uppercase tracking-wider text-[#F59E0B] hover:bg-[#1D1D21] font-bold">ZIP COMPLET</button>
                      </div>
                    )}
                  </div>
                </div>
                {currentBeat && <span className="font-mono text-[7px] text-[#8A8A93] truncate max-w-[120px]">{currentBeat.filename}</span>}
              </div>
            </div>

            <div data-testid="mixer-panel" className="control-panel rounded-sm p-3">
              <div className="flex items-center gap-2 mb-1.5"><Volume2 className="w-3 h-3 text-[#8A8A93]" /><span className="font-mono text-[9px] tracking-wider uppercase text-[#8A8A93]">MIXER</span></div>
              <StemMixer volumes={stemVolumes} onChange={(stem, val) => setStemVolumes(prev => ({ ...prev, [stem]: val }))} />
            </div>

            <div data-testid="history-panel" className="control-panel rounded-sm">
              <div className="flex items-center justify-between p-2.5 border-b border-[#27272A]">
                <span className="font-mono text-[9px] tracking-wider uppercase text-[#8A8A93]">HISTORIQUE</span>
                <span className="font-mono text-[8px] text-[#8A8A93]">{beats.length}</span>
              </div>
              <ScrollArea className="h-32">
                {beats.length === 0 ? <div className="flex items-center justify-center h-16"><p className="font-mono text-xs text-[#8A8A93]">Aucun beat</p></div>
                : <div className="divide-y divide-[#27272A]">
                    {beats.map(b => (
                      <div key={b.id} data-testid={`beat-row-${b.id}`} onClick={() => loadBeat(b)}
                        className={`history-row flex items-center justify-between px-2.5 py-1.5 cursor-pointer ${currentBeat?.id === b.id ? "bg-[#1D1D21]" : ""}`}>
                        <div className="flex items-center gap-2 min-w-0">
                          <div className={`w-1.5 h-1.5 rounded-full flex-shrink-0 ${currentBeat?.id === b.id ? "bg-[#F94144]" : "bg-[#27272A]"}`} />
                          <div className="min-w-0">
                            <p className="font-mono text-[9px] text-white truncate">{b.filename}</p>
                            <div className="flex items-center gap-1.5 mt-0.5">
                              <span className="font-mono text-[7px] text-[#F94144] uppercase">{b.style?.replace("_"," ")}</span>
                              <span className="font-mono text-[7px] text-[#8A8A93]">{b.bpm}bpm</span>
                              {b.info?.ai_enhanced && <span className="font-mono text-[6px] text-[#4361EE]">AI</span>}
                              {b.info?.mode === "pro" && <span className="font-mono text-[6px] text-[#F59E0B]">PRO</span>}
                              {b.info?.preset && <span className="font-mono text-[6px] text-[#10B981]">{b.info.preset.replace("_"," ")}</span>}
                            </div>
                          </div>
                        </div>
                        <button data-testid={`delete-${b.id}`} onClick={e => { e.stopPropagation(); handleDelete(b.id); }} className="w-5 h-5 hover:bg-[#27272A] rounded-sm flex items-center justify-center flex-shrink-0">
                          <Trash2 className="w-2.5 h-2.5 text-[#8A8A93] hover:text-[#F94144]" />
                        </button>
                      </div>
                    ))}
                  </div>}
              </ScrollArea>
            </div>
          </div>
        </div>
        <footer className="mt-4 text-center"><p className="font-mono text-[8px] text-[#8A8A93] tracking-[0.2em] uppercase">BEATMAKERKILLER / AI PRODUCTION ENGINE</p></footer>
      </div>
    </TooltipProvider>
  );
}
