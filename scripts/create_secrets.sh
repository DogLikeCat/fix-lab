#!/bin/bash

# Create the secrets.sh file if it doesn't exist
cat > scripts/secrets.sh << 'EOF'
# Add your secrets here
export API_KEY=""
EOF

# Make it readable only by the owner
chmod 600 .secrets.sh

echo ".secrets.sh created with empty API_KEY. Remember to fill it in!"
