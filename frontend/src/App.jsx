import { useState } from "react";
function App() {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [sources, setSources] = useState([]);

  async function askQuestion() {

    const response = await fetch(
      "http://127.0.0.1:8000/ask",
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          question: question
        })
      }
    );

    const data = await response.json();

    setAnswer(data.answer);
    setSources(data.sources);
  }

  return (
    <div>

      <h1>Academic RAG</h1>

      <input
        value={question}
        onChange={(e) =>
          setQuestion(e.target.value)
        }
        placeholder="Ask something..."
      />

      <button onClick={askQuestion}>
        Ask
      </button>

      <h3>Answer</h3>
      <p>{answer}</p>

      <h3>Retrieved Sources</h3>

      {sources.map((source, index) => (
        <p key={index}>
          {source}
        </p>
      ))}

    </div>
  );
}

export default App;