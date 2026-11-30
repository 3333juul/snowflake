# OCR Lookup

OCR Lookup rozpoznaje angielskie słowo pod kursorem i wyświetla wyniki z lokalnych słowników StarDict. Kolejne odczyty aktualizują to samo okno GTK. Rozpoznane słowo trafia do schowka, a `Esc` zamyka okno.

## Instalacja na NixOS

Uruchom polecenia z katalogu głównego konfiguracji.

```sh
nix build 'path:.#ocr-lookup'
nix run 'path:.#ocr-lookup'
```

W konfiguracji `desktop` Home Manager instaluje tę samą aplikację jako `ocr-lookup`. Uruchamia ją obecny skrót `Super+Ctrl+E`. Aplikacja wymaga sesji Wayland z Mango (`mmsg`) lub Hyprland (`hyprctl)) i korzysta z istniejących słowników użytkownika dla `sdcv`.

## Szybkość

Grim dostarcza zrzut jako nieskompresowany PPM. Aplikacja przekazuje obraz w skali szarości do natywnej biblioteki Tesseract. Oblicza pozycję kursora względem rzeczywistych wymiarów zrzutu i w pierwszej kolejności wybiera słowo, którego ramka obejmuje kursor.

OCR działa w tle i ponownie używa załadowanego modelu. Kolejny skrót kieruje żądanie przez D-Bus do działającej aplikacji. Aplikacja utrzymuje model do pięciu minut po zamknięciu okna i pamięta wyniki maksymalnie 64 wyszukiwań słownikowych.

Na hoście `desktop`, w teście z 12 syntetycznymi zrzutami jasnego i ciemnego tekstu w skali 1× i 2×, mediana etapu OCR wyniosła 12 ms z załadowanym modelem. Poprzedni skrypt osiągnął 142 ms przy uruchamianiu Tesseract dla każdego obrazu. Inicjalizacja modelu w tym teście zajęła 122 ms.

W osobnym teście z syntetycznym zrzutem w Mango pierwsze okno pojawiło się po około 0,9 s. Aktualizacja wyniku zajęła 50 ms, a ponowne otwarcie okna z załadowanym modelem 42 ms.
