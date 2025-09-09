document.getElementById('analyzeBtn').addEventListener('click', async () => {
    const team1 = document.getElementById('team1').value;
    const team2 = document.getElementById('team2').value;
    const resultDiv = document.getElementById('result');
    const loader = document.getElementById('loader');
    const coinCounter = document.getElementById('coin-counter');

    if (!team1 || !team2) {
        alert('Lütfen her iki takımın adını da girin.');
        return;
    }

    loader.style.display = 'block';
    resultDiv.innerHTML = '';
    document.getElementById('analyzeBtn').disabled = true;

    try {
        const response = await fetch('/analyze', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ team1, team2 }),
        });

        const data = await response.json();

        if (!response.ok) {
            // Hata mesajını göster
            throw new Error(data.error || 'Bilinmeyen bir hata oluştu.');
        }
        
        // Başarılı olursa sonucu ve güncel coini yazdır
        resultDiv.innerHTML = marked.parse(data.analysis);
        if (data.remaining_coins !== undefined) {
            coinCounter.innerText = `Kalan Hak: ${data.remaining_coins}`;
        }
        
    } catch (error) {
        resultDiv.innerHTML = `<p style="color: red;">Hata: ${error.message}</p>`;
        // Eğer hata mesajı ile birlikte coin bilgisi geldiyse onu da güncelle
        // Örneğin coin yetersiz hatasında sayaç güncellenmez ama iade durumunda güncellenir.
        // Bu kısmı daha da geliştirmek için sunucudan gelen her yanıtta coin bilgisi arayabiliriz.
        // Şimdilik sadece başarılı durumda güncelliyoruz.
    } finally {
        loader.style.display = 'none';
        document.getElementById('analyzeBtn').disabled = false;
    }
});