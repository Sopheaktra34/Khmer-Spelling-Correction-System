$(document).ready(function () {
  const inputText = $("#inputText");
  const outputDiv = $("#output");
  const charCount = $("#charCount");
  const clearBtn = $("#clearBtn");
  const uploadBtn = $("#uploadBtn");
  const fileInput = $("#fileInput");
  const feedbackAlert = $("#feedbackAlert");
  const likeBtn = $("#likeBtn");
  const dislikeBtn = $("#dislikeBtn");
  const copyBtn = $("#copyBtn"); // Added missing copyBtn
  const copyAlert = $("#copyAlert");
  const outputActions = $(".output-actions");
  const darkModeToggle = $("#darkModeToggle");
  const suggestionsPanel = $("#suggestionsPanel");

  // Update character count
  function updateCharCount() {
    const text = inputText.val();
    charCount.text(`${text.length}/10000`);
    if (text.length > 10000) charCount.addClass("text-danger");
    else charCount.removeClass("text-danger");
  }

  // Highlight + show corrections
  function displayCorrection(response) {
    const correctedText = response.corrected || "";
    const highlights = response.highlights || [];

    let highlightedText = correctedText;

    // Insert colored highlights in corrected text
    highlights.forEach((item, index) => {
      const correctedWord = item.corrected;
      // Add background color highlight
      const numberedWord = `<span class="corrected-word" style="background-color: #fff3cd; padding: 2px 4px; border-radius: 3px;">${correctedWord}<sup class="no-copy">${
        index + 1
      }</sup></span>`;
      highlightedText = highlightedText.split(correctedWord).join(numberedWord);
    });

    outputDiv.html(highlightedText);

    // Build suggestions panel
    if (response.suggestions && response.suggestions !== "គ្មានការកែតម្រូវ។") {
      let suggestionList = "<p class='fw-bold mb-1'>ការកែតម្រូវ៖</p>";
      highlights.forEach((item, index) => {
        const originalWord = item.original;
        const correctedWord = item.corrected;
        suggestionList += `<div><sup>${
          index + 1
        }</sup> ${originalWord} → ${correctedWord}</div>`;
      });
      suggestionsPanel.html(suggestionList).removeClass("d-none");
    } else {
      suggestionsPanel.addClass("d-none").html("");
    }

    if (correctedText.trim() !== "") outputActions.removeClass("d-none");
    else outputActions.addClass("d-none");
  }

  // Debounce for input changes
  let debounceTimer;
  inputText.on("input", function () {
    updateCharCount();
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(function () {
      const text = inputText.val();
      if (text.length === 0) {
        outputDiv.html("លទ្ធផលនឹងបង្ហាញនៅទីនេះ...");
        outputActions.addClass("d-none");
        suggestionsPanel.addClass("d-none").html("");
        return;
      }

      $.ajax({
        url: "/ajax_correct",
        method: "POST",
        data: { text: text },
        success: function (response) {
          displayCorrection(response);
        },
        error: function () {
          outputDiv.html(
            '<span class="text-danger">⚠️ មានបញ្ហាក្នុងការកែអក្ខរាវិរុទ្ធ។ សូមព្យាយាមម្តងទៀត។</span>'
          );
          outputActions.addClass("d-none");
          suggestionsPanel.addClass("d-none").html("");
        },
      });
    }, 500);
  });

  // Clear
  clearBtn.on("click", function () {
    inputText.val("");
    outputDiv.html("លទ្ធផលនឹងបង្ហាញនៅទីនេះ...");
    updateCharCount();
    outputActions.addClass("d-none");
    suggestionsPanel.addClass("d-none").html("");
  });

  // File upload
  uploadBtn.on("click", function () {
    fileInput.click();
  });

  fileInput.on("change", function () {
    const file = this.files[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = function (e) {
        inputText.val(e.target.result);
        inputText.trigger("input");
      };
      if (file.type === "text/plain") {
        reader.readAsText(file);
      } else {
        alert("⚠️ បញ្ចូលតែឯកសារអត្ថបទ (.txt) សម្រាប់ពេលនេះ។");
      }
    }
  });

  // Copy
  copyBtn.on("click", function () {
    const textToCopy = outputDiv.clone().find("sup").remove().end().text();
    navigator.clipboard
      .writeText(textToCopy)
      .then(() => {
        copyAlert.removeClass("d-none").fadeIn();
        setTimeout(() => {
          copyAlert.fadeOut(() => copyAlert.addClass("d-none"));
        }, 3000);
      })
      .catch((err) => console.error("Failed to copy text: ", err));
  });

  // Feedback
  function sendFeedback(feedbackType) {
    const originalText = inputText.val();
    $.ajax({
      url: "/save_history",
      method: "POST",
      data: { text: originalText, feedback: feedbackType },
      success: function (response) {
        if (response.status === "success") {
          feedbackAlert.removeClass("d-none").fadeIn();
          setTimeout(
            () => feedbackAlert.fadeOut(() => feedbackAlert.addClass("d-none")),
            3000
          );
        }
      },
      error: function (xhr, status, error) {
        console.error("Error sending feedback: ", status, error);
      },
    });
  }

  likeBtn.on("click", function () {
    sendFeedback("like");
  });
  dislikeBtn.on("click", function () {
    sendFeedback("dislike");
  });

  // Dark Mode Toggle
  darkModeToggle.on("click", function () {
    $("body").toggleClass("dark-mode");
    const isDarkMode = $("body").hasClass("dark-mode");
    localStorage.setItem("darkMode", isDarkMode);
    $(this).text(isDarkMode ? "☀️ Light Mode" : "🌙 Dark Mode");
    $(this).toggleClass("btn-outline-dark btn-outline-light");
  });

  // Load dark mode preference
  if (localStorage.getItem("darkMode") === "true") {
    $("body").addClass("dark-mode");
    darkModeToggle.text("☀️ Light Mode");
    darkModeToggle
      .removeClass("btn-outline-dark")
      .addClass("btn-outline-light");
  }

  updateCharCount();
});

