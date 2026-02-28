document.addEventListener('DOMContentLoaded', () => {
    const video = document.getElementById('camera-video');
    const canvas = document.getElementById('camera-canvas');
    const preview = document.getElementById('capture-preview');
    const errorAlert = document.getElementById('camera-error');
    const uploadStatus = document.getElementById('upload-status');

    const btnStart = document.getElementById('btn-start');
    const btnCapture = document.getElementById('btn-capture');
    const btnRetake = document.getElementById('btn-retake');
    const btnAnalyze = document.getElementById('btn-analyze');

    let stream = null;
    let capturedBlob = null;

    async function initCamera() {
        try {
            errorAlert.style.display = 'none';
            stream = await navigator.mediaDevices.getUserMedia({
                video: {
                    facingMode: 'environment',
                    width: { ideal: 1920 },
                    height: { ideal: 1080 }
                },
                audio: false
            });
            video.srcObject = stream;
            video.style.display = 'block';
            preview.style.display = 'none';
            btnStart.style.display = 'none';
            btnCapture.style.display = 'inline-flex';
            btnRetake.style.display = 'none';
            btnAnalyze.style.display = 'none';
        } catch (err) {
            console.error('Error accessing camera:', err);
            errorAlert.style.display = 'block';
            if (err.name === 'NotAllowedError') {
                errorAlert.textContent = 'Camera access denied. Please grant permissions and reload.';
            } else if (err.name === 'NotFoundError') {
                errorAlert.textContent = 'No camera device found on this device.';
            } else {
                errorAlert.textContent = 'An error occurred while accessing the camera.';
            }
            btnStart.style.display = 'inline-flex';
            btnCapture.style.display = 'none';
        }
    }

    function stopCamera() {
        if (stream) {
            stream.getTracks().forEach(track => track.stop());
            stream = null;
        }
    }

    function captureFrame() {
        if (!stream) return;

        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;

        const ctx = canvas.getContext('2d');
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

        canvas.toBlob((blob) => {
            capturedBlob = blob;
            preview.src = URL.createObjectURL(blob);

            video.style.display = 'none';
            preview.style.display = 'block';
            btnCapture.style.display = 'none';
            btnRetake.style.display = 'inline-flex';
            btnAnalyze.style.display = 'inline-flex';

            stopCamera();
        }, 'image/jpeg', 0.9);
    }

    async function triggerAnalysis() {
        if (!capturedBlob) return;

        btnAnalyze.disabled = true;
        btnRetake.disabled = true;
        uploadStatus.style.display = 'block';
        uploadStatus.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Uploading for analysis...';

        const formData = new FormData();
        formData.append('image', capturedBlob, 'capture.jpg');

        try {
            const csrfToken = document.querySelector('meta[name="csrf-token"]').getAttribute('content');
            const response = await fetch('/api/upload_capture', {
                method: 'POST',
                headers: {
                    'X-CSRFToken': csrfToken
                },
                body: formData
            });

            const data = await response.json();
            if (response.ok) {
                uploadStatus.innerHTML = '<i class="fas fa-check" style="color: #10b981;"></i> ' + data.message + ' Redirecting...';
                window.location.href = `/design/${data.design_id}`;
            } else {
                throw new Error(data.error || 'Upload failed');
            }
        } catch (err) {
            uploadStatus.innerHTML = '<i class="fas fa-times" style="color: #ef4444;"></i> Error: ' + err.message;
            btnAnalyze.disabled = false;
        } finally {
            btnRetake.disabled = false;
        }
    }

    btnCapture.addEventListener('click', captureFrame);
    btnRetake.addEventListener('click', initCamera);
    btnAnalyze.addEventListener('click', triggerAnalysis);
    btnStart.addEventListener('click', initCamera);

    window.addEventListener('beforeunload', stopCamera);

    initCamera();
});
