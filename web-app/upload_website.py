import boto3

def upload_website():
    """Upload website content to the new S3 bucket"""
    s3 = boto3.client('s3', region_name='eu-west-1')
    bucket_name = 'rangers.lootnanny.com'
    api_url = 'https://gxj20apa60.execute-api.eu-west-1.amazonaws.com/dev/rangers'
    
    # Create the index.html with the actual API URL
    html_content = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Cyrene Ranger Tracker</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background-color: #1a1a1a;
            color: #ffffff;
        }}
        .container {{
            background-color: #2d2d2d;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.3);
        }}
        h1 {{
            text-align: center;
            color: #4CAF50;
            margin-bottom: 30px;
        }}
        .ranger-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-top: 20px;
        }}
        .ranger-card {{
            background-color: #3d3d3d;
            padding: 20px;
            border-radius: 8px;
            border-left: 4px solid #4CAF50;
        }}
        .ranger-name {{
            font-size: 1.2em;
            font-weight: bold;
            margin-bottom: 10px;
            color: #4CAF50;
        }}
        .kill-time {{
            margin-bottom: 10px;
            color: #cccccc;
        }}
        .status {{
            font-weight: bold;
        }}
        .ready {{
            color: #4CAF50;
        }}
        .cooldown {{
            color: #ff9800;
        }}
        .loading {{
            text-align: center;
            color: #4CAF50;
            font-style: italic;
        }}
        .error {{
            color: #f44336;
            text-align: center;
            padding: 20px;
        }}
        .last-updated {{
            text-align: center;
            margin-top: 20px;
            color: #888888;
            font-size: 0.9em;
        }}
        .refresh-button {{
            background-color: #4CAF50;
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 5px;
            cursor: pointer;
            margin: 10px 0;
        }}
        .refresh-button:hover {{
            background-color: #45a049;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Cyrene Ranger Tracker</h1>
        <button class="refresh-button" onclick="refreshData()">Refresh Data</button>
        <div id="loading" class="loading">Loading ranger data...</div>
        <div id="error" class="error" style="display: none;"></div>
        <div id="ranger-grid" class="ranger-grid" style="display: none;"></div>
        <div id="last-updated" class="last-updated"></div>
    </div>
    
    <script>
        const API_ENDPOINT = '{api_url}';
        const RANGERS = ['Desert Ranger', 'Biome Ranger', 'Zel Ranger', 'Robot Ranger', 'Atlas Ranger', 'Swamp Ranger'];
        
        async function loadRangerData() {{
            try {{
                const response = await fetch(API_ENDPOINT);
                if (!response.ok) {{
                    throw new Error(`HTTP error! status: ${{response.status}}`);
                }}
                const data = await response.json();
                return data;
            }} catch (error) {{
                console.error('Error loading ranger data:', error);
                throw error;
            }}
        }}
        
        function renderRangers(rangerData) {{
            const grid = document.getElementById('ranger-grid');
            grid.innerHTML = '';
            
            RANGERS.forEach(ranger => {{
                const card = document.createElement('div');
                card.className = 'ranger-card';
                
                const data = rangerData[ranger] || {{}};
                // Parse Unix timestamp as UTC and convert to local time
                let lastKilled = null;
                if (data.last_killed) {{
                    // Create date from Unix timestamp (milliseconds) - this automatically converts to local time
                    lastKilled = new Date(parseInt(data.last_killed)*1000);
                }}
                const status = calculateStatus(lastKilled);
                
                // Format the timestamp in local timezone
                let timeDisplay = 'Never';
                if (lastKilled) {{
                    // Use browser's local timezone for display
                    timeDisplay = lastKilled.toLocaleString('en-GB', {{
                        year: 'numeric',
                        month: '2-digit',
                        day: '2-digit',
                        hour: '2-digit',
                        minute: '2-digit',
                        second: '2-digit'
                    }}) + ' (Local)';
                }}
                
                card.innerHTML = `
                    <div class="ranger-name">${{ranger}}</div>
                    <div class="kill-time">
                        Last killed: ${{timeDisplay}}
                    </div>
                `;
                
                grid.appendChild(card);
            }});
        }}
        
        function calculateStatus(lastKilled) {{
            if (!lastKilled) {{
                return {{ text: 'Never Killed', class: 'ready' }};
            }}
            
            const now = new Date();
            const timeSinceKill = now - lastKilled;
            const cooldownHours = 24;
            const cooldownMs = cooldownHours * 60 * 60 * 1000;
            
            if (timeSinceKill >= cooldownMs) {{
                return {{ text: 'Ready to Kill', class: 'ready' }};
            }} else {{
                return {{ text: 'On Cooldown', class: 'cooldown' }};
            }}
        }}
        
        function updateLastUpdated() {{
            const now = new Date();
            const timeDisplay = now.toLocaleString('en-GB', {{
                timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone,
                year: 'numeric',
                month: '2-digit',
                day: '2-digit',
                hour: '2-digit',
                minute: '2-digit',
                second: '2-digit'
            }}) + ' (Local)';
            document.getElementById('last-updated').textContent = `Last updated: ${{timeDisplay}}`;
        }}
        
        async function refreshData() {{
            try {{
                document.getElementById('loading').style.display = 'block';
                document.getElementById('error').style.display = 'none';
                document.getElementById('ranger-grid').style.display = 'none';
                
                const data = await loadRangerData();
                
                document.getElementById('loading').style.display = 'none';
                document.getElementById('ranger-grid').style.display = 'grid';
                renderRangers(data);
                updateLastUpdated();
            }} catch (error) {{
                document.getElementById('loading').style.display = 'none';
                document.getElementById('error').style.display = 'block';
                document.getElementById('error').textContent = 
                    `Error loading data: ${{error.message}}`;
            }}
        }}
        
        // Initial load
        refreshData();
        
        // Auto-refresh every 30 seconds
        setInterval(refreshData, 30000);
    </script>
</body>
</html>'''
    
    try:
        print(f"📦 Uploading website to S3 bucket: {bucket_name}")
        
        # Upload the index.html file
        s3.put_object(
            Bucket=bucket_name,
            Key='index.html',
            Body=html_content,
            ContentType='text/html'
        )
        
        print("✅ Website uploaded successfully!")
        print(f"🌐 S3 Website URL: http://{bucket_name}.s3-website.eu-west-1.amazonaws.com")
        print(f"🌍 Custom Domain URL: https://{bucket_name}")
        
    except Exception as e:
        print(f"❌ Error uploading website: {e}")

if __name__ == '__main__':
    upload_website()
