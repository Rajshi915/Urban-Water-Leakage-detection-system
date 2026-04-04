import { useEffect, useRef } from 'react';

export const useAlertAudio = () => {
  // UseRef isliye use kiya taaki React re-render hone par audio bar-bar load na ho
  const criticalAudio = useRef(null);
  const warningAudio = useRef(null);

  useEffect(() => {
    // Component mount hote hi Audio objects initialize karo
    criticalAudio.current = new Audio("C:\Users\hp\Desktop\hackathon\aquavision\src\sounds\siren.mp3.mpeg");
    warningAudio.current = new Audio("C:\Users\hp\Desktop\hackathon\aquavision\src\sounds\beep.mp3.mpeg");

    // 🔴 CRITICAL alert wali aawaz loop mein bajni chahiye
    criticalAudio.current.loop = true; 
  }, []);

  // Aawaz chalane ka function
  const playAudio = (alertType) => {
    // Pehle saari chal rhi aawaz band karo
    stopAudio();

    if (alertType === 'CONTAMINATION') {
      // .catch() zaroori hai browser autoplay error handle karne ke liye
      criticalAudio.current.play().catch(err => console.log("User needs to interact first!"));
    } else if (alertType === 'LEAK') {
      warningAudio.current.play().catch(err => console.log("User needs to interact first!"));
    }
  };

  // Aawaz rokne ka function
  const stopAudio = () => {
    if (criticalAudio.current) {
      criticalAudio.current.pause();
      criticalAudio.current.currentTime = 0; // Wapas zero second se start karne ke liye
    }
    if (warningAudio.current) {
      warningAudio.current.pause();
      warningAudio.current.currentTime = 0;
    }
  };

  return { playAudio, stopAudio };
};