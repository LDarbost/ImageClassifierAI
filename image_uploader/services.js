"use strict";

const MODEL_URLS = [
  "https://teachablemachine.withgoogle.com/models/FGBMj-TmE/", 
  "https://teachablemachine.withgoogle.com/models/j07eV2caH/",
  "https://teachablemachine.withgoogle.com/models/OnaqYXxsz/"
];

let models = [];
let inputImage = null;
let allPredictions = [[], [], []];
let modelsLoaded = false;
let lastPredictionKey = "";
let uiNeedsUpdate = false;

async function loadAllModels() {
  try {
    const promises = MODEL_URLS.map(url =>
      tmImage.load(url + "model.json", url + "metadata.json")
    );
    models = await Promise.all(promises);
    modelsLoaded = true;
    console.log("All 3 models ready");
    uiNeedsUpdate = true;
  } catch (err) {
    console.error("Error loading models:", err);
  }
}

function setup() {
  const canvas = createCanvas(640, 480);
  canvas.parent("image_container");
  background(243, 244, 246);

  loadAllModels();

  document.getElementById("imageUpload").addEventListener("change", async function (event) {
    const file = event.target.files[0];
    if (!file) return;

    if (!modelsLoaded) {
      console.warn("Models not ready yet");
      return;
    }

    const img = createImg(URL.createObjectURL(file), "", "", async () => {
      img.hide();
      inputImage = img;

      try {
        const predictionPromises = models.map(m => m.predict(img.elt));
        const results = await Promise.all(predictionPromises);
        allPredictions = results.map(res =>
          [...res].sort((a, b) => b.probability - a.probability)
        );
        uiNeedsUpdate = true;
      } catch (err) {
        console.error("Prediction error:", err);
      }
    });
  });
}

function draw() {
  background(243, 244, 246);
  if (inputImage) {
    image(inputImage, 0, 0, width, height);
  }

  if (uiNeedsUpdate) {
    uiNeedsUpdate = false;
    updateUI();
  }
}

function updateUI() {
  for (let i = 0; i < MODEL_URLS.length; i++) {
    const displayDiv = document.getElementById(`res-${i}`);
    
    if (!modelsLoaded) {
      displayDiv.innerHTML = "<p class='status-text'>Loading model...</p>";
      continue;
    }

    if (allPredictions[i].length > 0) {
      // Grab ONLY the top prediction (index 0)
      const topPrediction = allPredictions[i][0];
      const percent = topPrediction.probability * 100;
      let wording = "";
      
      // --- NEW FIX: Intercept and fix the truncated Teachable Machine name ---
      let displayName = topPrediction.className;
      if (displayName.includes("No Eyeglasse")) {
        displayName = "No Eyeglasses";
      }
      // ----------------------------------------------------------------------

      // Agent Confidence thresholds
      if (percent >= 80) {
        wording = "is";
      } else if (percent >= 60) {
        wording = "is likely";
      } else {
        wording = "could be";
      }

      // Output exactly one sentence using the fixed 'displayName'
      displayDiv.innerHTML = `
        <div class="prediction-item" style="border-bottom: none; padding-bottom: 0;">
          <span>Subject ${wording} <strong>${displayName}</strong></span>
          <span class="confidence-badge">${percent.toFixed(0)}%</span>
        </div>
      `;
    } else {
      displayDiv.innerHTML = "<p class='status-text'>Pending upload...</p>";
    }
  }
}