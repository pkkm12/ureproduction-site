import "@/App.css";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { Toaster } from "sonner";
import BeatGenerator from "@/components/BeatGenerator";

function App() {
  return (
    <div className="beat-app">
      <Toaster
        theme="dark"
        position="bottom-right"
        toastOptions={{
          style: {
            background: '#121214',
            border: '1px solid #27272A',
            color: '#FFFFFF',
            fontFamily: 'IBM Plex Sans, sans-serif',
          },
        }}
      />
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<BeatGenerator />} />
        </Routes>
      </BrowserRouter>
    </div>
  );
}

export default App;
