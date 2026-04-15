import { useState, useEffect, useRef, useCallback } from "react";
import axios from "axios";
import { toast } from "sonner";
import { Slider } from "@/components/ui/slider";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import {
  Play,
  Pause,
  Download,
  Trash2,
  Zap,
  Clock,
  Music,
  Volume2,
  Loader2,
} from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const MOODS = [
  { id: "dark", label: "DARK", desc: "Sombre & menaçant" },
  { id: "melodic", label: "MELODIC", desc: "Mélodique & atmosphérique" },
  { id: "hard", label: "HARD", desc: "Agressif & percutant" },
  { id: "chill", label: "CHILL", desc: "Détendu & smooth" },
  { id: "aggressive", label: "AGGRESSIVE", desc: "Brutal & intense" },
];

function WaveformDisplay({ waveformData, isPlaying, currentTime, duration }) {
  const barCount = waveformData?.length || 0;
  const progress = duration > 0 ? currentTime / duration : 0;
  const activeBar = Math.floor(progress * barCount);

  if (!waveformData || barCount === 0) {
    return (
      <div
        data-testid="waveform-empty"
        className="flex items-center justify-center h-full"
      >
        <p className="font-mono text-xs tracking-[0.2em] uppercase text-[#8A8A93]">
          AUCUN BEAT CHARGE
        </p>
      </div>
    );
  }

  return (
    <div
      data-testid="waveform-display"
      className="flex items-end gap-[1px] h-full px-1"
    >
      {waveformData.map((val, i) => {
        const height = Math.max(2, val * 100);
        const isPast = i <= activeBar;
        return (
          <div
            key={i}
            className="waveform-bar flex-1 min-w-[1px] rounded-sm origin-bottom"
            style={{
              height: `${height}%`,
              backgroundColor: isPast ? "#F94144" : "#27272A",
            }}
          />
        );
      })}
    </div>
  );
}

function LoadingWaveform() {
  return (
    <div
      data-testid="loading-waveform"
      className="flex items-end justify-center gap-1 h-full"
    >
      {Array.from({ length: 8 }).map((_, i) => (
        <div
          key={i}
          className="loading-bar w-2 bg-[#F94144] rounded-sm origin-bottom"
          style={{ height: "60%", animationDelay: `${i * 0.1}s` }}
        />
      ))}
    </div>
  );
}

export default function BeatGenerator() {
  const [bpm, setBpm] = useState(140);
  const [duration, setDuration] = useState(8);
  const [mood, setMood] = useState("dark");
  const [isGenerating, setIsGenerating] = useState(false);
  const [currentBeat, setCurrentBeat] = useState(null);
  const [beats, setBeats] = useState([]);
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [audioDuration, setAudioDuration] = useState(0);
  const [progress, setProgress] = useState(0);
  const audioRef = useRef(null);
  const progressInterval = useRef(null);

  const fetchBeats = useCallback(async () => {
    try {
      const res = await axios.get(`${API}/beats`);
      setBeats(res.data);
    } catch (err) {
      console.error("Failed to fetch beats:", err);
    }
  }, []);

  useEffect(() => {
    fetchBeats();
  }, [fetchBeats]);

  useEffect(() => {
    return () => {
      if (progressInterval.current) clearInterval(progressInterval.current);
      if (audioRef.current) {
        audioRef.current.pause();
        audioRef.current = null;
      }
    };
  }, []);

  const startProgressTracking = () => {
    if (progressInterval.current) clearInterval(progressInterval.current);
    progressInterval.current = setInterval(() => {
      if (audioRef.current) {
        setCurrentTime(audioRef.current.currentTime);
        if (audioRef.current.duration) {
          setProgress(
            (audioRef.current.currentTime / audioRef.current.duration) * 100
          );
        }
      }
    }, 50);
  };

  const handleGenerate = async () => {
    setIsGenerating(true);
    setProgress(0);
    if (audioRef.current) {
      audioRef.current.pause();
      setIsPlaying(false);
    }

    try {
      const res = await axios.post(`${API}/beats/generate`, {
        bpm,
        duration,
        mood,
      });
      setCurrentBeat(res.data);
      toast.success("Beat généré avec succès !");
      fetchBeats();
    } catch (err) {
      console.error("Generation failed:", err);
      toast.error("Erreur lors de la génération du beat");
    } finally {
      setIsGenerating(false);
    }
  };

  const handlePlay = () => {
    if (!currentBeat) return;

    if (audioRef.current && isPlaying) {
      audioRef.current.pause();
      setIsPlaying(false);
      if (progressInterval.current) clearInterval(progressInterval.current);
      return;
    }

    if (audioRef.current && !isPlaying) {
      audioRef.current.play();
      setIsPlaying(true);
      startProgressTracking();
      return;
    }

    const audio = new Audio(`${API}/beats/${currentBeat.id}/audio`);
    audioRef.current = audio;

    audio.onloadedmetadata = () => {
      setAudioDuration(audio.duration);
    };

    audio.onended = () => {
      setIsPlaying(false);
      setCurrentTime(0);
      setProgress(0);
      if (progressInterval.current) clearInterval(progressInterval.current);
    };

    audio.play();
    setIsPlaying(true);
    startProgressTracking();
  };

  const handleDownload = () => {
    if (!currentBeat) return;
    const link = document.createElement("a");
    link.href = `${API}/beats/${currentBeat.id}/audio`;
    link.download = currentBeat.filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    toast.success("Téléchargement lancé !");
  };

  const handleDelete = async (beatId) => {
    try {
      await axios.delete(`${API}/beats/${beatId}`);
      if (currentBeat?.id === beatId) {
        setCurrentBeat(null);
        if (audioRef.current) {
          audioRef.current.pause();
          audioRef.current = null;
        }
        setIsPlaying(false);
      }
      fetchBeats();
      toast.success("Beat supprimé");
    } catch (err) {
      toast.error("Erreur lors de la suppression");
    }
  };

  const handleLoadBeat = (beat) => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current = null;
    }
    setIsPlaying(false);
    setCurrentTime(0);
    setProgress(0);
    setCurrentBeat(beat);
  };

  const formatTime = (seconds) => {
    const m = Math.floor(seconds / 60);
    const s = Math.floor(seconds % 60);
    return `${m}:${s.toString().padStart(2, "0")}`;
  };

  return (
    <TooltipProvider>
      <div className="relative z-10 w-full max-w-7xl mx-auto px-4 md:px-8 py-6">
        {/* Header */}
        <header
          data-testid="app-header"
          className="flex items-center justify-between mb-8"
        >
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 bg-[#F94144] rounded-sm flex items-center justify-center">
              <Zap className="w-4 h-4 text-white" strokeWidth={2.5} />
            </div>
            <div>
              <h1 className="font-heading text-xl font-black tracking-tighter uppercase text-white">
                TRAP STUDIO
              </h1>
              <p className="font-mono text-[10px] tracking-[0.2em] uppercase text-[#8A8A93]">
                AI BEAT GENERATOR
              </p>
            </div>
          </div>
          <div className="font-mono text-xs text-[#8A8A93] tracking-wider">
            v1.0
          </div>
        </header>

        {/* Main Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Left - Controls */}
          <div className="lg:col-span-4 space-y-4">
            {/* BPM Control */}
            <div
              data-testid="bpm-control"
              className="control-panel rounded-sm p-5"
            >
              <div className="flex items-center justify-between mb-4">
                <span className="font-mono text-xs tracking-[0.2em] uppercase text-[#8A8A93]">
                  BPM
                </span>
                <span
                  data-testid="bpm-value"
                  className="font-mono text-2xl font-medium text-white tracking-tight"
                >
                  {bpm}
                </span>
              </div>
              <div className="slider-custom">
                <Slider
                  data-testid="bpm-slider"
                  value={[bpm]}
                  onValueChange={(v) => setBpm(v[0])}
                  min={60}
                  max={200}
                  step={1}
                  className="w-full"
                />
              </div>
              <div className="flex justify-between mt-2">
                <span className="font-mono text-[10px] text-[#8A8A93]">
                  60
                </span>
                <span className="font-mono text-[10px] text-[#8A8A93]">
                  200
                </span>
              </div>
            </div>

            {/* Duration Control */}
            <div
              data-testid="duration-control"
              className="control-panel rounded-sm p-5"
            >
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-2">
                  <Clock className="w-3 h-3 text-[#8A8A93]" />
                  <span className="font-mono text-xs tracking-[0.2em] uppercase text-[#8A8A93]">
                    DUREE
                  </span>
                </div>
                <span
                  data-testid="duration-value"
                  className="font-mono text-2xl font-medium text-white tracking-tight"
                >
                  {duration}s
                </span>
              </div>
              <Select
                data-testid="duration-select"
                value={String(duration)}
                onValueChange={(v) => setDuration(Number(v))}
              >
                <SelectTrigger
                  data-testid="duration-select-trigger"
                  className="bg-[#09090B] border-[#27272A] text-white font-mono text-sm focus:border-[#F94144]"
                >
                  <SelectValue />
                </SelectTrigger>
                <SelectContent className="bg-[#121214] border-[#27272A]">
                  <SelectItem value="4" className="font-mono text-sm">
                    4 secondes
                  </SelectItem>
                  <SelectItem value="8" className="font-mono text-sm">
                    8 secondes
                  </SelectItem>
                  <SelectItem value="16" className="font-mono text-sm">
                    16 secondes
                  </SelectItem>
                  <SelectItem value="30" className="font-mono text-sm">
                    30 secondes
                  </SelectItem>
                  <SelectItem value="60" className="font-mono text-sm">
                    60 secondes
                  </SelectItem>
                </SelectContent>
              </Select>
            </div>

            {/* Mood Selector */}
            <div
              data-testid="mood-control"
              className="control-panel rounded-sm p-5"
            >
              <div className="flex items-center gap-2 mb-4">
                <Music className="w-3 h-3 text-[#8A8A93]" />
                <span className="font-mono text-xs tracking-[0.2em] uppercase text-[#8A8A93]">
                  AMBIANCE
                </span>
              </div>
              <div className="grid grid-cols-2 gap-2">
                {MOODS.map((m) => (
                  <button
                    key={m.id}
                    data-testid={`mood-${m.id}`}
                    onClick={() => setMood(m.id)}
                    className={`mood-card rounded-sm p-3 text-left ${mood === m.id ? "active" : ""}`}
                  >
                    <span className="font-mono text-xs font-bold tracking-wider text-white block">
                      {m.label}
                    </span>
                    <span className="font-body text-[10px] text-[#8A8A93] mt-0.5 block">
                      {m.desc}
                    </span>
                  </button>
                ))}
              </div>
            </div>

            {/* Generate Button */}
            <button
              data-testid="generate-button"
              onClick={handleGenerate}
              disabled={isGenerating}
              className={`generate-btn w-full rounded-sm py-4 px-6 font-mono text-sm font-bold tracking-[0.15em] uppercase text-white flex items-center justify-center gap-3 ${isGenerating ? "animate-pulse-glow" : ""}`}
            >
              {isGenerating ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  <span className="generating-indicator">GENERATION...</span>
                </>
              ) : (
                <>
                  <Zap className="w-4 h-4" strokeWidth={2.5} />
                  GENERER LE BEAT
                </>
              )}
            </button>
          </div>

          {/* Right - Player & History */}
          <div className="lg:col-span-8 space-y-4">
            {/* Player Panel */}
            <div
              data-testid="player-panel"
              className="player-panel rounded-sm p-6"
            >
              {/* Beat Info Bar */}
              <div className="flex items-center justify-between mb-4">
                <div>
                  {currentBeat ? (
                    <div className="flex items-center gap-4">
                      <span className="font-mono text-xs tracking-[0.2em] uppercase text-[#F94144]">
                        {currentBeat.mood.toUpperCase()}
                      </span>
                      <span className="font-mono text-xs text-[#8A8A93]">
                        {currentBeat.bpm} BPM
                      </span>
                      <span className="font-mono text-xs text-[#8A8A93]">
                        {currentBeat.key}
                      </span>
                      <span className="font-mono text-xs text-[#8A8A93]">
                        {currentBeat.duration}s
                      </span>
                    </div>
                  ) : (
                    <span className="font-mono text-xs tracking-[0.2em] uppercase text-[#8A8A93]">
                      PRET A GENERER
                    </span>
                  )}
                </div>
                <div className="font-mono text-xs text-[#8A8A93]">
                  {currentBeat
                    ? `${formatTime(currentTime)} / ${formatTime(audioDuration || currentBeat.duration)}`
                    : "--:-- / --:--"}
                </div>
              </div>

              {/* Waveform */}
              <div className="h-32 mb-4 bg-[#09090B] border border-[#27272A] rounded-sm overflow-hidden p-2">
                {isGenerating ? (
                  <LoadingWaveform />
                ) : (
                  <WaveformDisplay
                    waveformData={currentBeat?.waveform_data}
                    isPlaying={isPlaying}
                    currentTime={currentTime}
                    duration={audioDuration || (currentBeat?.duration ?? 0)}
                  />
                )}
              </div>

              {/* Progress Bar */}
              <div className="h-1 bg-[#27272A] rounded-full mb-4 overflow-hidden">
                <div
                  data-testid="progress-bar"
                  className="h-full bg-[#F94144] transition-all duration-100"
                  style={{ width: `${progress}%` }}
                />
              </div>

              {/* Controls */}
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <button
                        data-testid="play-button"
                        onClick={handlePlay}
                        disabled={!currentBeat}
                        className="w-10 h-10 bg-[#F94144] hover:bg-[#FF5A5D] disabled:opacity-40 rounded-sm flex items-center justify-center transition-colors duration-150 active:scale-[0.98]"
                      >
                        {isPlaying ? (
                          <Pause
                            className="w-4 h-4 text-white"
                            strokeWidth={2.5}
                          />
                        ) : (
                          <Play
                            className="w-4 h-4 text-white ml-0.5"
                            strokeWidth={2.5}
                          />
                        )}
                      </button>
                    </TooltipTrigger>
                    <TooltipContent className="bg-[#121214] border-[#27272A] text-white font-mono text-xs">
                      {isPlaying ? "Pause" : "Lecture"}
                    </TooltipContent>
                  </Tooltip>

                  <Tooltip>
                    <TooltipTrigger asChild>
                      <button
                        data-testid="download-button"
                        onClick={handleDownload}
                        disabled={!currentBeat}
                        className="w-10 h-10 bg-[#121214] hover:bg-[#1D1D21] border border-[#27272A] disabled:opacity-40 rounded-sm flex items-center justify-center transition-colors duration-150 active:scale-[0.98]"
                      >
                        <Download className="w-4 h-4 text-white" />
                      </button>
                    </TooltipTrigger>
                    <TooltipContent className="bg-[#121214] border-[#27272A] text-white font-mono text-xs">
                      Télécharger WAV
                    </TooltipContent>
                  </Tooltip>

                  <Volume2 className="w-4 h-4 text-[#8A8A93] ml-2" />
                </div>

                {currentBeat && (
                  <span
                    data-testid="current-filename"
                    className="font-mono text-[10px] text-[#8A8A93] tracking-wider truncate max-w-[200px]"
                  >
                    {currentBeat.filename}
                  </span>
                )}
              </div>
            </div>

            {/* History Panel */}
            <div
              data-testid="history-panel"
              className="control-panel rounded-sm"
            >
              <div className="flex items-center justify-between p-4 border-b border-[#27272A]">
                <span className="font-mono text-xs tracking-[0.2em] uppercase text-[#8A8A93]">
                  HISTORIQUE
                </span>
                <span className="font-mono text-[10px] text-[#8A8A93]">
                  {beats.length} beats
                </span>
              </div>
              <ScrollArea className="h-64">
                {beats.length === 0 ? (
                  <div className="flex items-center justify-center h-32">
                    <p className="font-mono text-xs text-[#8A8A93]">
                      Aucun beat généré
                    </p>
                  </div>
                ) : (
                  <div className="divide-y divide-[#27272A]">
                    {beats.map((beat) => (
                      <div
                        key={beat.id}
                        data-testid={`beat-row-${beat.id}`}
                        className={`history-row flex items-center justify-between px-4 py-3 cursor-pointer ${currentBeat?.id === beat.id ? "bg-[#1D1D21]" : ""}`}
                        onClick={() => handleLoadBeat(beat)}
                      >
                        <div className="flex items-center gap-4 min-w-0">
                          <div
                            className={`w-2 h-2 rounded-full flex-shrink-0 ${currentBeat?.id === beat.id ? "bg-[#F94144]" : "bg-[#27272A]"}`}
                          />
                          <div className="min-w-0">
                            <p className="font-mono text-xs text-white truncate">
                              {beat.filename}
                            </p>
                            <div className="flex items-center gap-3 mt-0.5">
                              <span className="font-mono text-[10px] text-[#F94144] uppercase">
                                {beat.mood}
                              </span>
                              <span className="font-mono text-[10px] text-[#8A8A93]">
                                {beat.bpm} BPM
                              </span>
                              <span className="font-mono text-[10px] text-[#8A8A93]">
                                {beat.key}
                              </span>
                              <span className="font-mono text-[10px] text-[#8A8A93]">
                                {beat.duration}s
                              </span>
                            </div>
                          </div>
                        </div>
                        <div className="flex items-center gap-2 flex-shrink-0">
                          <Tooltip>
                            <TooltipTrigger asChild>
                              <button
                                data-testid={`download-beat-${beat.id}`}
                                onClick={(e) => {
                                  e.stopPropagation();
                                  const link = document.createElement("a");
                                  link.href = `${API}/beats/${beat.id}/audio`;
                                  link.download = beat.filename;
                                  document.body.appendChild(link);
                                  link.click();
                                  document.body.removeChild(link);
                                }}
                                className="w-7 h-7 hover:bg-[#27272A] rounded-sm flex items-center justify-center transition-colors"
                              >
                                <Download className="w-3 h-3 text-[#8A8A93]" />
                              </button>
                            </TooltipTrigger>
                            <TooltipContent className="bg-[#121214] border-[#27272A] text-white font-mono text-xs">
                              Télécharger
                            </TooltipContent>
                          </Tooltip>
                          <Tooltip>
                            <TooltipTrigger asChild>
                              <button
                                data-testid={`delete-beat-${beat.id}`}
                                onClick={(e) => {
                                  e.stopPropagation();
                                  handleDelete(beat.id);
                                }}
                                className="w-7 h-7 hover:bg-[#27272A] rounded-sm flex items-center justify-center transition-colors"
                              >
                                <Trash2 className="w-3 h-3 text-[#8A8A93] hover:text-[#F94144]" />
                              </button>
                            </TooltipTrigger>
                            <TooltipContent className="bg-[#121214] border-[#27272A] text-white font-mono text-xs">
                              Supprimer
                            </TooltipContent>
                          </Tooltip>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </ScrollArea>
            </div>
          </div>
        </div>

        {/* Footer */}
        <footer className="mt-8 text-center">
          <p className="font-mono text-[10px] text-[#8A8A93] tracking-[0.2em] uppercase">
            TRAP STUDIO / POWERED BY AI
          </p>
        </footer>
      </div>
    </TooltipProvider>
  );
}
