const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ||
  "http://127.0.0.1:8000"
).replace(/\/$/, "");

async function readResponse(response) {
  const data = await response.json().catch(() => null);

  if (!response.ok) {
    let message = "The request failed.";

    if (typeof data?.detail === "string") {
      message = data.detail;
    } else if (Array.isArray(data?.detail)) {
      message = data.detail
        .map((error) => error.msg || "Invalid input")
        .join(", ");
    }

    throw new Error(message);
  }

  return data;
}

export async function checkBackendHealth() {
  const controller = new AbortController();
  const timeoutId = setTimeout(
    () => controller.abort(),
    5000
  );

  try {
    const response = await fetch(
      `${API_BASE_URL}/health`,
      {
        signal: controller.signal,
      }
    );

    return await readResponse(response);
  } catch (error) {
    if (error.name === "AbortError") {
      throw new Error("Backend health check timed out.");
    }

    throw error;
  } finally {
    clearTimeout(timeoutId);
  }
}

export async function analyzeResumeJob(
  resumeFile,
  jobDescription
) {
  const formData = new FormData();

  formData.append("resume_file", resumeFile);
  formData.append("job_description", jobDescription);

  // Do not apply a short client timeout here.
  // Local Ollama analysis can take several minutes.
  const response = await fetch(
    `${API_BASE_URL}/api/analysis/resume-job`,
    {
      method: "POST",
      body: formData,
    }
  );

  return readResponse(response);
}

export async function startResumeJob(
  resumeFile,
  jobDescription
) {
  const formData = new FormData();

  formData.append("resume_file", resumeFile);
  formData.append("job_description", jobDescription);

  const response = await fetch(
    `${API_BASE_URL}/api/analysis/resume-job/start`,
    {
      method: "POST",
      body: formData,
    }
  );

  return readResponse(response);
}

export async function getResumeJobStatus(jobId) {
  const response = await fetch(
    `${API_BASE_URL}/api/analysis/resume-job/${encodeURIComponent(jobId)}/status`
  );
  return readResponse(response);
}