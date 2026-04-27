const output = document.getElementById('output');
const titleInput = document.getElementById('title');
const notesInput = document.getElementById('notes');
const decisionInput = document.getElementById('decision');
const fileInput = document.getElementById('file');
const bookIdInput = document.getElementById('bookId');
const chapterNumberInput = document.getElementById('chapterNumber');

function writeOutput(value) {
  output.textContent = typeof value === 'string' ? value : JSON.stringify(value, null, 2);
}

function writeResponse(data) {
  writeOutput(data);
  if (data && data.needs_user_action) {
    alert(data.next_action || 'Review required.');
    return;
  }
}

function currentBookId() {
  const value = Number(bookIdInput.value);
  if (!value) {
    alert('Please enter a valid book ID first.');
    throw new Error('Missing book id');
  }
  return value;
}

async function postJson(url, payload) {
  const response = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || 'Request failed');
  }
  return data;
}

document.getElementById('createBookBtn').addEventListener('click', async () => {
  try {
    const data = await postJson('/books', { title: titleInput.value });
    bookIdInput.value = data.id;
    writeResponse(data);
    alert('Book created');
  } catch (error) {
    alert(error.message);
    writeOutput(error.message);
  }
});

document.getElementById('uploadBtn').addEventListener('click', async () => {
  try {
    if (!fileInput.files.length) {
      alert('Choose a CSV or Excel file first.');
      return;
    }
    const formData = new FormData();
    formData.append('file', fileInput.files[0]);
    const response = await fetch('/upload', { method: 'POST', body: formData });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || 'Upload failed');
    }
    writeResponse(data);
    alert('File uploaded');
  } catch (error) {
    alert(error.message);
    writeOutput(error.message);
  }
});

document.getElementById('outlineBtn').addEventListener('click', async () => {
  try {
    const data = await postJson(`/books/${currentBookId()}/outline`, {
      notes_before: notesInput.value,
      decision: decisionInput.value,
    });
    writeResponse(data);
    alert('Outline generated');
  } catch (error) {
    alert(error.message);
    writeOutput(error.message);
  }
});

document.getElementById('chapterBtn').addEventListener('click', async () => {
  try {
    const chapterNumber = chapterNumberInput.value ? Number(chapterNumberInput.value) : null;
    const data = await postJson(`/books/${currentBookId()}/chapters`, {
      chapter_number: chapterNumber,
      notes: notesInput.value || null,
      decision: decisionInput.value,
    });
    writeResponse(data);
    alert('Chapter generated');
  } catch (error) {
    alert(error.message);
    writeOutput(error.message);
  }
});

document.getElementById('listBtn').addEventListener('click', async () => {
  try {
    const response = await fetch(`/books/${currentBookId()}/chapters`);
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || 'Could not load chapters');
    }
    writeResponse(data);
  } catch (error) {
    alert(error.message);
    writeOutput(error.message);
  }
});

document.getElementById('compileBtn').addEventListener('click', async () => {
  try {
    const data = await postJson(`/books/${currentBookId()}/compile`, {
      decision: decisionInput.value,
      notes: notesInput.value || null,
    });
    writeResponse(data);
    alert('Book compiled');
  } catch (error) {
    alert(error.message);
    writeOutput(error.message);
  }
});