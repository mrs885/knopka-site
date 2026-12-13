# knopka-site
КнопкА — сервис сетевой безопасности

GitHub Pages публикует storefront из `old_version/` как корень сайта
`knopka.onlinedesk.online`. В artifact также добавляются корневой `CNAME` и
`.nojekyll`. Design2.0 остаётся в корне репозитория и не попадает на домен
магазина. Содержимое storefront восстановлено из нейтральной checkout-версии
`c40d507` без упоминаний VPN; изменена только техническая маршрутизация через
переданный приложением `api_base`.

Изменения в `old_version/`, `CNAME` или самом workflow автоматически публикуют
storefront после push в `main`. Ручная публикация доступна в GitHub Actions:
**Deploy Storefront to GitHub Pages → Run workflow**. В поле `ref` можно
указать `main`, тег или конкретный commit SHA. Перед сборкой workflow проверяет
наличие главной страницы, payment-status страниц, кнопки оплаты, оферты и
payment URL builder, все локальные ссылки в HTML и отсутствие терминов
`VPN`/`ВПН`.

Storefront показывает единый payment form: Device ID из query-параметра можно
изменить вручную, а пустое поле использует настроенный fallback ID. Три периода
ведут на server-owned `/buy`: месяц без `months`, 3 месяца с `months=3`, год с
`months=12`. При прямом заходе используется PROD proxy
`https://proxy.onlinedesk.online:8443`; переданный приложением `api_base` имеет
приоритет.

Локальная проверка storefront:

```bash
python3 scripts/check-storefront.py old_version
```

Основной Design2.0 публикуется независимо на Cloudflare Workers Static Assets:

`https://knopkavpn.onlinedesk.online/`

Сборка включает только root landing, platform pages, manuals и assets. Магазин
из `old_version/` в этот artifact не попадает. Проверка и сборка:

```bash
scripts/build-main-site.sh
```

Публикация выполняется отдельной командой и требует Workers/DNS deploy token в
окружении; секрет в репозитории не хранится:

```bash
CLOUDFLARE_API_TOKEN=... scripts/deploy-main-site.sh
```
