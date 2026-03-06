import { GoogleGenAI } from "@google/genai";

const apiKey = process.env.API_KEY || '';
const ai = new GoogleGenAI({ apiKey });

export const generateAnalysis = async (context: string, prompt: string) => {
  if (!apiKey) {
    return "Demo Mode: API Key not configured. Please add your Gemini API Key to the environment variables to unlock real AI insights.";
  }

  try {
    const model = 'gemini-2.5-flash-latest'; // Using Flash for speed in dashboard context
    const fullPrompt = `You are a specialized financial analyst AI for the "Lumina Finance" platform.
    
    Context Data:
    ${context}
    
    User Query:
    ${prompt}
    
    Provide a concise, professional financial insight. Use markdown for formatting.`;

    const response = await ai.models.generateContent({
      model: 'gemini-2.5-flash-latest',
      contents: fullPrompt,
    });

    return response.text || "No analysis generated.";
  } catch (error) {
    console.error("Gemini API Error:", error);
    return "Error generating analysis. Please check system logs.";
  }
};