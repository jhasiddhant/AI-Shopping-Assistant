document.addEventListener('DOMContentLoaded', () => {
    const userInput = document.getElementById('user-input');
    const sendBtn = document.getElementById('send-btn');
    const newChatBtn = document.getElementById('new-chat');
    const chatMessages = document.querySelector('.chat-messages');
    const welcomeContainer = document.querySelector('.welcome-container');

    sendBtn.addEventListener('click', sendMessage);
    newChatBtn.addEventListener('click', () => {
        location.reload();
    });
    userInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            sendMessage();
        }
    });

    document.querySelectorAll('.prompt').forEach(prompt => {
        prompt.addEventListener('click', () => {
            userInput.value = prompt.textContent.replace(/"/g, '');
            sendMessage();
        });
    });

    function sendMessage() {
        const messageText = userInput.value.trim();
        if (messageText === '') return;

        if (welcomeContainer) {
            welcomeContainer.style.display = 'none';
        }

        appendMessage(messageText, 'user');
        userInput.value = '';

        fetch('http://127.0.0.1:8000/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ query: messageText }),
        })
        .then(response => response.json())
        .then(data => {
            console.log('Response data:', data);
            let message = data.message || data.response || 'No response received';
            
            // If there are products, append them to the message as a formatted list
            if (data.products && data.products.length > 0) {
                message += '\n\n🛍️ **Recommended Products:**\n';
                data.products.forEach((product, index) => {
                    if (product.link) {
                        message += `\n${index + 1}. **[${product.name}](${product.link})**\n`;
                    } else {
                        message += `\n${index + 1}. **${product.name}**\n`;
                    }
                    message += `   💰 Price: ₹${product.price}\n`;
                    if (product.ratings) {
                        message += `   ⭐ Rating: ${product.ratings} (${product.no_of_ratings} reviews)\n`;
                    }
                });
            }
            
            appendMessage(message, 'bot');
        })
        .catch(error => {
            console.error('Error:', error);
            appendMessage('Sorry, something went wrong.', 'bot');
        });
    }

    function appendMessage(text, sender) {
        const messageDiv = document.createElement('div');
        messageDiv.classList.add('message', `${sender}-message`);
        
        // Convert markdown-style formatting to HTML for better display
        const formattedText = text
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank">$1</a>')
            .replace(/\n/g, '<br>');
        
        messageDiv.innerHTML = formattedText;
        chatMessages.appendChild(messageDiv);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }
});