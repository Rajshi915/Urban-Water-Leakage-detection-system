import React, { useEffect } from 'react';
import { useAlertAudio } from './useAlertAudio'; // Hook import kiya

export default function CommandCenter() {
  const { playAudio, stopAudio } = useAlertAudio(); // Hook se functions nikaale
  
  // Maan lo backend se koi naya alert aaya aur is variable mein set hua
  const activeAlertType = "CONTAMINATION"; // "LEAK", "CONTAMINATION", ya null

  // Jaise hi activeAlertType change hoga, yeh trigger hoga
  useEffect(() => {
    if (activeAlertType === "CONTAMINATION") {
      playAudio('CONTAMINATION'); // Siren start
    } else if (activeAlertType === "LEAK") {
      playAudio('LEAK'); // Beep start
    } else {
      stopAudio(); // Agar sab normal hai toh aawaz band
    }
  }, [activeAlertType]);

  return (
    <div className="p-10 text-white">
        <h1>Command Center</h1>
        {/* Tumhare aage ka dashboard UI */}
        
        {/* Buttons Test karne ke liye */}
        <div className="mt-5 space-x-4">
            <button onClick={() => playAudio('CONTAMINATION')} className="bg-red-600 p-2 rounded">Test Siren</button>
            <button onClick={() => stopAudio()} className="bg-green-600 p-2 rounded">Mark Resolved (Stop Siren)</button>
        </div>
    </div>
  );
}