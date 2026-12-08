
import API_BASE_URL from "../config/api";

export async function sendMessage(question) {
  try {
    const response = await fetch(`${API_BASE_URL}/api/chat`, {
      method: "POST",

      headers: {
        "Content-Type": "application/json",
      },

      body: JSON.stringify({
        question: question,
      }),
    });

    if (!response.ok) {
      throw new Error("Erreur lors de la communication avec le serveur");
    }

    const data = await response.json();

    return data;

  } catch (error) {
    console.error("Erreur API :", error);
    throw error;
  }
}

