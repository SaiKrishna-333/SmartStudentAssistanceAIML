const API_URL = 'http://localhost:5000/api';
let token = localStorage.getItem('token');
let user = JSON.parse(localStorage.getItem('user') || '{}');
let students = [];

// Check authentication
if (!token || user.role !== 'teacher') {
    window.location.href = '/';
}

// Set teacher name
document.getElementById('teacherName').textContent = user.name;

// Logout function
function logout() {
    localStorage.clear();
    window.location.href = '/';
}

// API request helper
async function apiRequest(endpoint, options = {}) {
    const response = await fetch(`${API_URL}${endpoint}`, {
        ...options,
        headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json',
            ...options.headers
        }
    });

    if (!response.ok) {
        throw new Error('API request failed');
    }

    return response.json();
}

// Tab switching
function showTab(tabName) {
    // Hide all tabs
    document.querySelectorAll('.tab-content').forEach(tab => {
        tab.style.display = 'none';
    });

    // Remove active class from all nav tabs
    document.querySelectorAll('.nav-tab').forEach(tab => {
        tab.classList.remove('active');
    });

    // Show selected tab
    document.getElementById(tabName + 'Tab').style.display = 'block';

    // Add active class to clicked nav tab
    event.target.classList.add('active');

    // Load tab data
    loadTabData(tabName);
}

// Load data for each tab
async function loadTabData(tabName) {
    switch (tabName) {
        case 'home':
            await loadHomeData();
            break;
        case 'attendance':
            await loadStudentsForAttendance();
            break;
        case 'marks':
            await loadStudentsForMarks();
            break;
        case 'feedbacks':
            await loadFeedbacks();
            break;
        case 'analytics':
            await loadAnalytics();
            break;
        case 'atrisk':
            await loadAtRiskStudents();
            break;
    }
}

// Load home page data
async function loadHomeData() {
    try {
        const analytics = await apiRequest('/teacher/analytics');

        document.getElementById('totalStudents').textContent = analytics.total_students;
        document.getElementById('avgAttendance').textContent = analytics.average_attendance.toFixed(1) + '%';
        document.getElementById('avgScore').textContent = analytics.average_predicted_score.toFixed(1);
        document.getElementById('atRiskCount').textContent = analytics.at_risk_count;

        // Load alerts
        const alertsData = await apiRequest('/teacher/alerts');
        const alertsHtml = alertsData.alerts.map(alert => {
            const icon = alert.type === 'warning' ? '⚠️' : '💬';
            return `<p>${icon} ${alert.message}</p>`;
        }).join('');
        document.getElementById('alertsList').innerHTML = alertsHtml || 'No alerts';

        // Load class mood
        const moodData = await apiRequest('/teacher/class-mood');
        document.getElementById('classMood').innerHTML = `
            <div style="display: flex; gap: 20px; align-items: center;">
                <div>
                    <h4>Happiness Score</h4>
                    <div class="value" style="font-size: 2rem; color: #667eea;">${moodData.happiness_score}%</div>
                </div>
                <div>
                    <h4>Engagement Level</h4>
                    <div class="value" style="font-size: 1.5rem;">${moodData.engagement_level}</div>
                </div>
                <div>
                    <p>😊 Positive: ${moodData.mood_distribution.Positive}</p>
                    <p>😐 Neutral: ${moodData.mood_distribution.Neutral}</p>
                    <p>😞 Negative: ${moodData.mood_distribution.Negative}</p>
                </div>
            </div>
        `;

        // Load recent logs
        const logs = await apiRequest('/teacher/attendance-logs?limit=7');
        const logsHtml = logs.map(log =>
            `<p>${log.date}: ${log.cnn_count} students detected</p>`
        ).join('');
        document.getElementById('recentLogs').innerHTML = logsHtml || 'No logs yet';

        // Load recent feedbacks
        const feedbacks = await apiRequest('/teacher/feedbacks?limit=5');
        const feedbacksHtml = feedbacks.map(fb => {
            const emoji = fb.mood === 'Positive' ? '😊' : fb.mood === 'Negative' ? '😞' : '😐';
            return `<p>${emoji} ${fb.student_id}: ${fb.feedback_text.substring(0, 50)}...</p>`;
        }).join('');
        document.getElementById('recentFeedbacks').innerHTML = feedbacksHtml || 'No feedbacks yet';

    } catch (error) {
        console.error('Error loading home data:', error);
    }
}

// Upload classroom photo
async function uploadPhoto(input) {
    const file = input.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('image', file);

    try {
        const response = await fetch(`${API_URL}/teacher/upload-photo`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${token}`
            },
            body: formData
        });

        const data = await response.json();
        document.getElementById('uploadResult').innerHTML = `
            <div class="stat-card">
                <h3>Students Detected</h3>
                <div class="value">${data.student_count}</div>
                <p>📊 Attention Level: ${data.attention_level}%</p>
                <p>⚡ Status: ${data.class_status}</p>
                <p>📅 Date: ${data.date}</p>
            </div>
        `;
    } catch (error) {
        document.getElementById('uploadResult').innerHTML =
            '<p class="risk-danger">Error uploading photo</p>';
    }
}

// Load students for attendance
async function loadStudentsForAttendance() {
    try {
        students = await apiRequest('/teacher/students');

        const html = students.map(student => `
            <div style="margin: 10px 0; display: flex; justify-content: space-between; align-items: center;">
                <span>${student.name} (${student.student_id})</span>
                <input type="number" min="0" max="100" value="80" 
                       id="att_${student.student_id}" style="width: 80px;">
            </div>
        `).join('');

        document.getElementById('studentsList').innerHTML = html;
    } catch (error) {
        console.error('Error loading students:', error);
    }
}

// Save attendance
async function saveAttendance() {
    const date = document.getElementById('attendanceDate').value;
    if (!date) {
        alert('Please select a date');
        return;
    }

    for (const student of students) {
        const attendance = document.getElementById(`att_${student.student_id}`).value;

        await apiRequest('/teacher/attendance', {
            method: 'POST',
            body: JSON.stringify({
                student_id: student.student_id,
                date: date,
                attendance_pct: parseFloat(attendance)
            })
        });
    }

    alert('Attendance saved successfully!');
}

// Load students for marks
async function loadStudentsForMarks() {
    try {
        students = await apiRequest('/teacher/students');

        const select = document.getElementById('studentSelect');
        select.innerHTML = students.map(s =>
            `<option value="${s.student_id}">${s.name} (${s.student_id})</option>`
        ).join('');
    } catch (error) {
        console.error('Error loading students:', error);
    }
}

// Save marks
async function saveMarks() {
    const data = {
        student_id: document.getElementById('studentSelect').value,
        subject: document.getElementById('subject').value,
        marks: parseFloat(document.getElementById('marks').value),
        max_marks: parseFloat(document.getElementById('maxMarks').value),
        exam_type: document.getElementById('examType').value,
        date: document.getElementById('examDate').value
    };

    try {
        await apiRequest('/teacher/marks', {
            method: 'POST',
            body: JSON.stringify(data)
        });

        alert('Marks saved successfully!');
        document.getElementById('marks').value = '';
        document.getElementById('subject').value = '';
    } catch (error) {
        alert('Error saving marks');
    }
}

// Load feedbacks with mood chart
async function loadFeedbacks() {
    try {
        const feedbacks = await apiRequest('/teacher/feedbacks?limit=100');

        // Count moods
        const moodCounts = { Positive: 0, Neutral: 0, Negative: 0 };
        feedbacks.forEach(fb => {
            moodCounts[fb.mood] = (moodCounts[fb.mood] || 0) + 1;
        });

        // Create pie chart
        new Chart(document.getElementById('moodChart'), {
            type: 'pie',
            data: {
                labels: ['Positive', 'Neutral', 'Negative'],
                datasets: [{
                    data: [moodCounts.Positive, moodCounts.Neutral, moodCounts.Negative],
                    backgroundColor: ['#2ecc71', '#f39c12', '#e74c3c']
                }]
            }
        });

        // Display feedbacks
        const html = feedbacks.slice(0, 10).map(fb => {
            const emoji = fb.mood === 'Positive' ? '😊' : fb.mood === 'Negative' ? '😞' : '😐';
            return `<p>${emoji} <strong>${fb.student_id}</strong>: ${fb.feedback_text}</p>`;
        }).join('');
        document.getElementById('feedbacksList').innerHTML = html;

    } catch (error) {
        console.error('Error loading feedbacks:', error);
    }
}

// Load analytics charts
async function loadAnalytics() {
    try {
        const analytics = await apiRequest('/teacher/analytics');

        // Risk distribution chart
        const riskData = analytics.risk_distribution || {};
        new Chart(document.getElementById('riskChart'), {
            type: 'bar',
            data: {
                labels: ['Safe', 'Needs Improvement', 'At Risk'],
                datasets: [{
                    label: 'Number of Students',
                    data: [riskData.Safe || 0, riskData['Needs Improvement'] || 0, riskData['At Risk'] || 0],
                    backgroundColor: ['#2ecc71', '#f39c12', '#e74c3c']
                }]
            }
        });

        // Attendance trend
        const logs = await apiRequest('/teacher/attendance-logs?limit=30');
        new Chart(document.getElementById('attendanceTrend'), {
            type: 'line',
            data: {
                labels: logs.map(l => l.date),
                datasets: [{
                    label: 'Students Present',
                    data: logs.map(l => l.cnn_count),
                    borderColor: '#667eea',
                    fill: false
                }]
            }
        });

    } catch (error) {
        console.error('Error loading analytics:', error);
    }
}

// Load at-risk students
async function loadAtRiskStudents() {
    try {
        const atRisk = await apiRequest('/teacher/at-risk');

        const html = atRisk.map(student => `
            <div class="stat-card">
                <h3>${student.student_id}</h3>
                <p>Predicted Score: ${student.predicted_score.toFixed(1)}</p>
                <p class="risk-danger">Status: ${student.risk_level}</p>
            </div>
        `).join('');

        document.getElementById('atriskList').innerHTML = html || '<p>No at-risk students</p>';
    } catch (error) {
        console.error('Error loading at-risk students:', error);
    }
}

// Load initial data
loadHomeData();
