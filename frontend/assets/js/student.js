const API_URL = 'http://localhost:5000/api';
let token = localStorage.getItem('token');
let user = JSON.parse(localStorage.getItem('user') || '{}');
let studentId = '';

// Check authentication
if (!token || user.role !== 'student') {
    window.location.href = '/';
}

// Get student ID from email
async function getStudentId() {
    // In real app, this would come from user profile
    // For demo, extract from email
    const emailPrefix = user.email.split('@')[0];
    if (emailPrefix.startsWith('student')) {
        const num = emailPrefix.replace('student', '');
        studentId = 'S00' + num;
    } else {
        studentId = 'S001'; // Default
    }
}

getStudentId();

// Set student name
document.getElementById('studentName').textContent = user.name;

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
    document.querySelectorAll('.tab-content').forEach(tab => {
        tab.style.display = 'none';
    });

    document.querySelectorAll('.nav-tab').forEach(tab => {
        tab.classList.remove('active');
    });

    document.getElementById(tabName + 'Tab').style.display = 'block';
    event.target.classList.add('active');

    loadTabData(tabName);
}

// Load data for each tab
async function loadTabData(tabName) {
    switch (tabName) {
        case 'home':
            await loadHomeData();
            break;
        case 'attendance':
            await loadAttendanceData();
            break;
        case 'marks':
            await loadMarksData();
            break;
        case 'performance':
            await loadPerformanceData();
            break;
    }
}

// Load home data
async function loadHomeData() {
    try {
        const dashboard = await apiRequest(`/student/dashboard/${studentId}`);

        document.getElementById('myAttendance').textContent = dashboard.attendance.toFixed(1) + '%';
        document.getElementById('myAvgMarks').textContent = dashboard.average_marks.toFixed(1);

        if (dashboard.prediction) {
            document.getElementById('myPredScore').textContent = dashboard.prediction.predicted_score.toFixed(1);

            const status = dashboard.prediction.risk_level;
            const statusEl = document.getElementById('myStatus');
            statusEl.textContent = status;
            statusEl.className = 'value ' + (
                status === 'Safe' ? 'risk-safe' :
                    status === 'Needs Improvement' ? 'risk-improvement' : 'risk-danger'
            );
        }

        // Load health score
        const healthData = await apiRequest(`/student/health-score/${studentId}`);
        if (healthData.total) {
            document.getElementById('healthScore').innerHTML = `
                <div style="display: flex; justify-content: space-around; align-items: center;">
                    <div style="text-align: center;">
                        <h1 style="color: white; font-size: 4rem; margin: 0;">${healthData.total}</h1>
                        <p style="color: white; font-size: 1.5rem;">${healthData.grade}</p>
                    </div>
                    <div style="text-align: left;">
                        <p>✅ Attendance: ${healthData.components.attendance}/30</p>
                        <p>✅ Marks: ${healthData.components.marks}/35</p>
                        <p>✅ Mood: ${healthData.components.mood}/15</p>
                        <p>✅ Assignments: ${healthData.components.assignments}/20</p>
                    </div>
                </div>
            `;
        }

        // Load smart suggestions
        const suggestionsData = await apiRequest(`/student/suggestions/${studentId}`);
        if (suggestionsData.suggestions) {
            document.getElementById('suggestions').innerHTML =
                suggestionsData.suggestions.map(s => `<p>${s}</p>`).join('');
        }

        // Recent feedbacks
        if (dashboard.feedbacks && dashboard.feedbacks.length > 0) {
            const html = dashboard.feedbacks.slice(0, 5).map(fb => {
                const emoji = fb.mood === 'Positive' ? '😊' : fb.mood === 'Negative' ? '😞' : '😐';
                return `<p>${emoji} ${fb.date}: ${fb.feedback_text}</p>`;
            }).join('');
            document.getElementById('myFeedbacks').innerHTML = html;
        }

    } catch (error) {
        console.error('Error loading home data:', error);
    }
}

// Load attendance data
async function loadAttendanceData() {
    try {
        const data = await apiRequest(`/student/dashboard/${studentId}`);

        // For simplicity, showing average attendance
        // In full implementation, would show detailed records
        document.getElementById('attendanceTable').innerHTML = `
            <p>Overall Attendance: ${data.attendance.toFixed(1)}%</p>
        `;
    } catch (error) {
        console.error('Error loading attendance:', error);
    }
}

// Load marks data
async function loadMarksData() {
    try {
        const marks = await apiRequest(`/student/marks/${studentId}`);

        if (marks.length > 0) {
            // Group by subject
            const subjects = {};
            marks.forEach(m => {
                if (!subjects[m.subject]) subjects[m.subject] = [];
                subjects[m.subject].push(m.percentage);
            });

            // Calculate averages
            const avgBySubject = Object.keys(subjects).map(subject => ({
                subject,
                avg: subjects[subject].reduce((a, b) => a + b, 0) / subjects[subject].length
            }));

            // Create chart
            new Chart(document.getElementById('marksChart'), {
                type: 'bar',
                data: {
                    labels: avgBySubject.map(s => s.subject),
                    datasets: [{
                        label: 'Average %',
                        data: avgBySubject.map(s => s.avg),
                        backgroundColor: '#667eea'
                    }]
                }
            });

            // Show table
            const table = `
                <table>
                    <tr><th>Subject</th><th>Marks</th><th>Max</th><th>%</th><th>Type</th><th>Date</th></tr>
                    ${marks.map(m => `
                        <tr>
                            <td>${m.subject}</td>
                            <td>${m.marks}</td>
                            <td>${m.max_marks}</td>
                            <td>${m.percentage.toFixed(1)}%</td>
                            <td>${m.exam_type}</td>
                            <td>${m.date}</td>
                        </tr>
                    `).join('')}
                </table>
            `;
            document.getElementById('marksTable').innerHTML = table;
        }
    } catch (error) {
        console.error('Error loading marks:', error);
    }
}

// Submit feedback
async function submitFeedback() {
    const text = document.getElementById('feedbackText').value;

    if (!text || text.length < 10) {
        alert('Please write at least 10 characters');
        return;
    }

    try {
        const result = await apiRequest('/student/feedback', {
            method: 'POST',
            body: JSON.stringify({
                student_id: studentId,
                feedback_text: text
            })
        });

        const emoji = result.mood === 'Positive' ? '😊' : result.mood === 'Negative' ? '😞' : '😐';
        document.getElementById('feedbackResult').innerHTML = `
            <div class="stat-card">
                <p>✅ Feedback submitted successfully!</p>
                <p>${emoji} <strong>Mood:</strong> ${result.mood}</p>
                <p>🏷️ <strong>Topic:</strong> ${result.topic}</p>
                <p>📊 <strong>Intensity:</strong> ${result.intensity}</p>
                <p><em>${result.summary}</em></p>
            </div>
        `;
        document.getElementById('feedbackText').value = '';
    } catch (error) {
        alert('Error submitting feedback');
    }
}

// Load performance data
async function loadPerformanceData() {
    try {
        const prediction = await apiRequest(`/student/prediction/${studentId}`);

        if (prediction && prediction.predicted_score) {
            document.getElementById('currentMetrics').innerHTML = `
                <p><strong>Predicted Score:</strong> ${prediction.predicted_score.toFixed(1)}/100</p>
                <p><strong>Risk Level:</strong> ${prediction.risk_level}</p>
                <p><strong>Study Hours/Week:</strong> ${prediction.study_hours.toFixed(1)}</p>
                <p><strong>Assignments Completed:</strong> ${prediction.assignments_completed.toFixed(1)}%</p>
            `;

            const recommendations = prediction.risk_level === 'At Risk' ?
                `<p class="risk-danger">🚨 Urgent Action Required</p>
                 <ul>
                    <li>Attend all classes</li>
                    <li>Complete pending assignments</li>
                    <li>Schedule meeting with teacher</li>
                    <li>Join study groups</li>
                 </ul>` :
                prediction.risk_level === 'Needs Improvement' ?
                    `<p class="risk-improvement">⚠️ Improvement Needed</p>
                 <ul>
                    <li>Increase study hours</li>
                    <li>Submit assignments on time</li>
                    <li>Ask questions in class</li>
                    <li>Review previous topics</li>
                 </ul>` :
                    `<p class="risk-safe">✅ Great Performance</p>
                 <ul>
                    <li>Maintain current study habits</li>
                    <li>Help other students</li>
                    <li>Explore advanced topics</li>
                    <li>Participate in projects</li>
                 </ul>`;

            document.getElementById('recommendations').innerHTML = recommendations;
        }
    } catch (error) {
        console.error('Error loading performance:', error);
    }
}

// Initialize
loadHomeData();
