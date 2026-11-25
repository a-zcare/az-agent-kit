# Языки и платформы

Начни с `$az-stack`, если стек неясен или проект новый. Он определяет языки и версии по файлам проекта, выбирает маршрут ниже и передаёт реализацию в `$az-flow`. Для существующего проекта используй его текущие фреймворки и команды сборки.

| Задача | Языки и технологии | Сценарий |
|---|---|---|
| Сайт, интерфейс, веб-приложение | HTML, CSS, JavaScript, TypeScript; React, Vue, Angular, Svelte; Vite для поддерживаемых проектов | `$az-web` |
| Веб-бэкенд и API | Node.js/TypeScript, Python, C#/.NET, Java/Kotlin, Go, Rust, PHP; HTTP и OpenAPI | `$az-web`, `$az-python` или `$az-systems`; контракты — `$az-api` |
| Расширение Chrome | TypeScript/JavaScript, HTML/CSS, Manifest V3; сборка и тест установленного расширения | `$az-web` + `$az-browser-qa` |
| .NET и Windows | C#, F#, VB.NET по проекту, ASP.NET Core, WPF, WinUI, XAML и PowerShell | `$az-microsoft` |
| Microsoft 365 и SharePoint | TypeScript/React и SPFx, Microsoft Graph, PowerShell, Teams и Office Add-ins | `$az-microsoft` |
| Power Platform и Dynamics | Power Fx, коннекторы, Dataverse; C# для расширений по стеку; AL для Business Central | `$az-microsoft` |
| Нативный Android | Kotlin, Java, Jetpack Compose или XML, Gradle, Android Studio | `$az-android` |
| Нативный iOS и macOS | Swift, SwiftUI, UIKit/AppKit; Objective-C для существующего кода; Xcode | `$az-apple` |
| Общий код для Android и iOS | Dart/Flutter, TypeScript/React Native или C#/.NET MAUI | `$az-crossplatform` |
| Автоматизация, данные и ИИ | Python, SQL, Bash, PowerShell; uv, pytest, Ruff и инструменты проекта | `$az-python` + `$az-data` или `$az-eval` |
| Сервисы, базы и CLI | Go, Rust, Java/Kotlin, PHP, C/C++, SQL; PostgreSQL и инструменты сборки проекта | `$az-systems` |

## Что зависит от окружения

- Для нативной сборки iOS или macOS нужен подходящий Mac с Xcode. Подпись и публикация требуют настройки аккаунта и проекта. Кроссплатформенный код всё равно проверяется на каждой целевой платформе.
- Android проверяется Gradle-задачами и, где требуется, на эмуляторе или устройстве. Windows desktop проверяется на Windows.
- Для проверки Microsoft 365, Graph и Power Platform с реальными сервисами может понадобиться отдельный тестовый tenant с подходящими разрешениями.
- Подмодули служат справочниками и примерами. Действующие SDK и зависимости выбираются по официальной документации и закреплённым версиям проекта. История главной ветки справочника не задаёт версию SDK.

[Каталог инструментов и исходников](CATALOG.md) · [Порядок разработки и проверки](PLAYBOOK.md)
