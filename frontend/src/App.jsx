import { useState } from "react";

function App() {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [sources, setSources] = useState([]);
  const [file, setFile] = useState(null);

  async function uploadFile() {
    if (!file) return;
    
    const formData = new FormData();
    formData.append("file", file);

    await fetch("http://127.0.0.1:8000/upload", {
      method: "POST",
      body: formData,
    });
    
    alert("File uploaded successfully!");
  }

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
    console.log("Data from backend:", data);
    setAnswer(data.answer);
    setSources(data.sources);
  }

  return (
    <div>
      <h1>Academic RAG</h1>

      <input type="file" onChange={(e) => setFile(e.target.files[0])} />
      <button onClick={uploadFile}>Upload File</button>
      
      <br /><br />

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
            
      {/* This checks if the answer is a list (Array) and extracts the text from the first item */}
      <p>{Array.isArray(answer) ? answer[0].text : (typeof answer === 'object' ? answer.text : answer)}</p>

      <h3>Retrieved Sources</h3>

      {sources && sources.map((source, index) => (
        <p key={index}>
          {source.text ? source.text : "No text available"}
        </p>
      ))}
    </div>
  );
}

export default App;