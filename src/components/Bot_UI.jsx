import React, { useState, useEffect, useRef } from 'react';
import SpeechRecognition, { useSpeechRecognition } from 'react-speech-recognition';
import { Send, Mic, Square, Volume2, Globe, X, MessageSquare } from 'lucide-react';
import axios from 'axios';
import { motion, AnimatePresence } from 'framer-motion';

const ChatBot = () => {
    const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

    const [isOpen, setIsOpen] = useState(false);
    const [language, setLanguage] = useState("en-US");
    const [messages, setMessages] = useState([
        { id: 1, text: "Hello! I am VacaBot. How can I help you?", sender: "bot" }
    ]);
    const [inputText, setInputText] = useState("");
    const [isLoading, setIsLoading] = useState(false);

    const messagesEndRef = useRef(null);

    // --- CHANGE 1: Track Input Source (Voice vs Text) ---
    const lastInputSource = useRef('text');

    const { transcript, listening, resetTranscript, browserSupportsSpeechRecognition } = useSpeechRecognition();

    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    }, [messages, isOpen]);

    // --- CHANGE 2: Detect Voice Input ---
    useEffect(() => {
        if (listening) {
            setInputText(transcript);
            lastInputSource.current = 'voice'; // <--- User is speaking!
        }
    }, [transcript, listening]);

    const toggleLanguage = () => {
        const newLang = language === "en-US" ? "ta-IN" : "en-US";
        setLanguage(newLang);
        resetTranscript();
        setMessages([{ id: Date.now(), text: newLang === "ta-IN" ? "வணக்கம்! நான் உங்களுக்கு எப்படி உதவ முடியும்?" : "Hello! How can I help you?", sender: "bot" }]);
    };

    const handleSend = async () => {
        if (!inputText.trim()) return;

        // Capture the source BEFORE we reset everything
        const currentSource = lastInputSource.current;

        const userMsg = { id: Date.now(), text: inputText, sender: "user" };
        setMessages(prev => [...prev, userMsg]);

        setInputText("");
        resetTranscript();
        setIsLoading(true);

        // Reset source to text for safety
        lastInputSource.current = 'text';

        try {
            const res = await axios.post(`${API_URL}/vacasitepy/chat`, {
                question: userMsg.text,
                language: language
            });

            const botText = res.data.answer;
            setMessages(prev => [...prev, { id: Date.now() + 1, text: botText, sender: "bot" }]);

            // --- CHANGE 3: Only Play Audio if Source was Voice ---
            if (currentSource === 'voice') {
                playTTS(botText);
            }

        } catch (error) {
            console.error("Error:", error);
            setMessages(prev => [...prev, { id: Date.now(), text: "Server Error.", sender: "bot", isError: true }]);
        } finally {
            setIsLoading(false);
        }
    };

    const playTTS = async (text) => {
        try {
            const res = await axios.post(`${API_URL}/vacasitepy/tts`, {
                text: text,
                language: language
            });
            if (res.data.success) {
                const audio = new Audio(`data:audio/mp3;base64,${res.data.audio}`);
                audio.play();
            }
        } catch (err) { console.error("TTS Failed", err); }
    };

    return (
        <div className="fixed bottom-5 right-5 z-50 font-sans">
            {!isOpen && (
                <motion.button whileHover={{ scale: 1.1 }} whileTap={{ scale: 0.9 }} onClick={() => setIsOpen(true)} className="bg-green-600 hover:bg-green-700 text-white p-4 rounded-full shadow-lg flex items-center justify-center transition-all">
                    <MessageSquare size={28} />
                </motion.button>
            )}

            <AnimatePresence>
                {isOpen && (
                    <motion.div initial={{ opacity: 0, y: 50, scale: 0.9 }} animate={{ opacity: 1, y: 0, scale: 1 }} exit={{ opacity: 0, y: 50, scale: 0.9 }} className="bg-white w-[350px] h-[500px] rounded-2xl shadow-2xl flex flex-col overflow-hidden border border-gray-200">
                        <div className="bg-green-700 p-4 flex justify-between items-center text-white">
                            <div className="flex items-center gap-2">
                                <div className="w-8 h-8 bg-white rounded-full flex items-center justify-center text-green-700 font-bold text-xs">VB</div>
                                <div><h3 className="font-bold text-sm">VacaBot</h3></div>
                            </div>
                            <div className="flex gap-2">
                                <button onClick={toggleLanguage} className="bg-green-800 px-2 py-1 rounded text-xs flex items-center gap-1"><Globe size={12} />{language === "en-US" ? "EN" : "தமிழ்"}</button>
                                <button onClick={() => setIsOpen(false)}><X size={20} /></button>
                            </div>
                        </div>

                        <div className="flex-1 bg-gray-50 p-4 overflow-y-auto space-y-3">
                            {messages.map((msg) => (
                                <div key={msg.id} className={`flex ${msg.sender === "user" ? "justify-end" : "justify-start"}`}>
                                    <div className={`max-w-[80%] p-3 rounded-lg text-sm shadow-sm relative group ${msg.sender === "user" ? "bg-green-600 text-white rounded-br-none" : "bg-white text-gray-800 border border-gray-200 rounded-bl-none"} ${msg.isError ? "bg-red-100 text-red-600 border-red-200" : ""}`}>
                                        {msg.text}
                                        {/* Manual Play Button (Always Available) */}
                                        {msg.sender === "bot" && !msg.isError && (
                                            <button onClick={() => playTTS(msg.text)} className="absolute -right-8 top-1 opacity-0 group-hover:opacity-100 text-gray-400 hover:text-green-600"><Volume2 size={16} /></button>
                                        )}
                                    </div>
                                </div>
                            ))}
                            {isLoading && <div className="p-3 text-xs text-gray-400">Typing...</div>}
                            <div ref={messagesEndRef} />
                        </div>

                        <div className="p-3 bg-white border-t border-gray-100">
                            <div className="flex items-center gap-2 bg-gray-100 rounded-full px-2 py-1 border border-gray-200">
                                {browserSupportsSpeechRecognition && (
                                    <button onClick={listening ? SpeechRecognition.stopListening : () => SpeechRecognition.startListening({ language: language, continuous: true })} className={`p-2 rounded-full ${listening ? "bg-red-500 text-white animate-pulse" : "text-gray-400 hover:text-green-600"}`}>
                                        {listening ? <Square size={16} fill="currentColor" /> : <Mic size={18} />}
                                    </button>
                                )}
                                <input
                                    type="text"
                                    value={inputText}
                                    // --- CHANGE 4: Detect Manual Typing ---
                                    onChange={(e) => {
                                        setInputText(e.target.value);
                                        if (!listening) lastInputSource.current = 'text'; // <--- User is typing manually!
                                    }}
                                    onKeyDown={(e) => e.key === "Enter" && handleSend()}
                                    placeholder={language === "ta-IN" ? "கேளுங்கள்..." : "Type your question..."}
                                    className="flex-1 bg-transparent border-none outline-none text-sm px-2 text-gray-700"
                                />
                                <button onClick={handleSend} disabled={!inputText.trim() || isLoading} className={`p-2 rounded-full ${!inputText.trim() ? "text-gray-300" : "bg-green-600 text-white"}`}><Send size={16} /></button>
                            </div>
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>
        </div>
    );
};

export default ChatBot;