# Reward Surface Inventory

Updated: 2026-03-26 (KST)

Money-cache v1 inventory of Korean point/cash/reward surfaces gathered from official web pages, official app guides, official press/blog posts, and official app-store listings.

Automation feasibility legend:

- `web-playwright`: Stable browser flow is plausible.
- `android-scrcpy_adb`: Android app flow is a realistic candidate.
- `discovery-only`: Keep for discovery and manual review only.
- `manual-only`: High-friction or sensor-heavy flow; do not auto-run in v1.

App entry paths marked with `inferred` are inferred from official naming or official screenshots, not directly clickable public web paths.

## Finance, payment, bank, and card surfaces

| Brand | Surface | Official URL | App entry path | Reward type | Surface type | Automation feasibility | Manual gates / blockers | Evidence |
|---|---|---|---|---|---|---|---|---|
| Naver Pay | Naver Pay main service | https://pay.naver.com/ | `Npay 앱/웹 > 혜택` (inferred) | reward/event hub | web + app | discovery-only | login, rotating campaigns | [Naver Pay](https://pay.naver.com/) |
| Naver Pay | 페이펫 키우기 | https://pay.naver.com/member/notice/200020221 | `Npay 앱 > 포인트 > 페이펫 키우기` | gamified point reward | app | android-scrcpy_adb | login, anti-abuse, campaign drift | [공지](https://pay.naver.com/member/notice/200020221) |
| Naver Pay | 해외 QR 결제 포인트 뽑기 | https://pay.naver.com/benefit/payment/detail/14080324733224 | `혜택 > 결제 혜택` | qualifying-payment reward | web + app | discovery-only | real transaction requirement | [상세](https://pay.naver.com/benefit/payment/detail/14080324733224) |
| Naver Pay | 포인트 적립 방식 공지 | https://new-m.pay.naver.com/member/notice/200020537 | `Npay 앱 > 포인트` (inferred) | points accrual guidance | web + app | discovery-only | real account context | [공지](https://new-m.pay.naver.com/member/notice/200020537) |
| KakaoPay | 혜택 소개 | https://story.kakaopay.com/318-kakaopay-benefit/ | `카카오페이 앱 > 혜택` | reward hub | app-first | android-scrcpy_adb | login, changing campaigns | [스토리](https://story.kakaopay.com/318-kakaopay-benefit/) |
| KakaoPay | 앱테크 총정리 | https://story.kakaopay.com/256-kakaopay-apptech/ | `카카오페이 앱 > 혜택 > 매일모으기` | quiz, mission, attendance-like rewards | app | android-scrcpy_adb | app-only, budget caps | [스토리](https://story.kakaopay.com/256-kakaopay-apptech/) |
| KakaoPay | 퀴즈타임 | https://story.kakaopay.com/150-kakaopay-quiztime/ | `카카오페이 앱 > 혜택 > 퀴즈타임` | quiz point reward | app | android-scrcpy_adb | time windows, dynamic question content | [스토리](https://story.kakaopay.com/150-kakaopay-quiztime/) |
| KakaoPay | 광고 상품 브로슈어 | https://common.kakaopaycdn.com/kakaopay-ad-adbiz/AD_PRODUCT_BROCHURE/2512_kakaopay_AD_product.pdf | `카카오페이 앱 > 혜택/만보기` (inferred) | ad-linked reward context | app | manual-only | ad budget, device/account verification | [브로슈어](https://common.kakaopaycdn.com/kakaopay-ad-adbiz/AD_PRODUCT_BROCHURE/2512_kakaopay_AD_product.pdf) |
| Toss | Toss main | https://toss.im/ | `토스 앱 > 혜택` (inferred) | reward hub | app-first | discovery-only | login, in-app dynamic cards | [Toss](https://toss.im/) |
| Toss | 2024 혜택 결산 | https://toss.im/tossfeed/article/2024benefit%3Fsrsltid%3DAfmBOorFMhGRr4_ZVfHhX77T1Hvs8Ym4vviY8Z-gO_emp2QICmWtpF_A | `토스 앱 > 혜택 > 미션/포인트` (inferred) | benefit summary | app | discovery-only | changing seasonal surfaces | [토스피드](https://toss.im/tossfeed/article/2024benefit%3Fsrsltid%3DAfmBOorFMhGRr4_ZVfHhX77T1Hvs8Ym4vviY8Z-gO_emp2QICmWtpF_A) |
| Toss | 만보기 | https://toss.im/tossfeed/article/toss-pedometer-four-million%3Fsrsltid%3DAfmBOoqTl0prsZpztIEP5H4t985prXSKu1Rg0TU8c4CmmDl49kHYoHqk | `토스 앱 > 혜택 > 만보기` | step-based reward | app | manual-only | health permissions, walking signal, anti-fraud | [토스피드](https://toss.im/tossfeed/article/toss-pedometer-four-million%3Fsrsltid%3DAfmBOoqTl0prsZpztIEP5H4t985prXSKu1Rg0TU8c4CmmDl49kHYoHqk) |
| Toss | Toss Ads | https://tossads.toss.im/ | `토스 앱 광고 연계 surface` (inferred) | ad/reward business surface | web + app | discovery-only | publisher-side context, not end-user claim flow | [Toss Ads](https://tossads.toss.im/) |
| KB Pay | KB mobile main | https://m.kbcard.com/ | `KB Pay 앱 > 홈/혜택` (inferred) | event and benefit hub | app + mobile web | android-scrcpy_adb | login, card binding | [KB 모바일](https://m.kbcard.com/) |
| KB Pay | Pointree guide | https://kbthink.com/main/living-finance/talk-cardnews/2025/pointree.html | `KB Pay 앱 > 홈 출석체크 / 혜택 오늘의 퀴즈` (inferred) | attendance, quiz, point conversion | app | android-scrcpy_adb | daily windows, app login | [KB Think](https://kbthink.com/main/living-finance/talk-cardnews/2025/pointree.html) |
| KB Pay | event example | https://m.kbcard.com/BON/DVIEW/MBBMCXHIABNC0026?evntSerno=286213 | `KB Pay 앱/모바일 이벤트` | event/campaign reward | mobile web + app | web-playwright | campaign expiry, login | [이벤트 예시](https://m.kbcard.com/BON/DVIEW/MBBMCXHIABNC0026?evntSerno=286213) |
| Shinhan SOL페이 / 신한플레이 | pLay guide | https://www.shinhancard.com/pconts/pLay/guide.html | `신한 SOL페이 > 디스커버` | app hub guidance | app | android-scrcpy_adb | app state, login | [가이드](https://www.shinhancard.com/pconts/pLay/guide.html) |
| Shinhan SOL페이 / 신한플레이 | 디스커버 1주년 보도자료 | https://www.shinhancard.com/pconts/company/html/promotion/press/1219996_3999.html | `신한플레이 > 디스커버 > 출석/보물찾기` (inferred) | attendance, treasure hunt, content missions | app | android-scrcpy_adb | event variability, draw conditions | [보도자료](https://www.shinhancard.com/pconts/company/html/promotion/press/1219996_3999.html) |
| Shinhan SOL페이 / 신한플레이 | 디스커버 미션 보도자료 | https://www.shinhancard.com/pconts/company/html/promotion/press/1224226_3999.html | `신한플레이 > 디스커버 > 미션` (inferred) | mission reward | app | android-scrcpy_adb | campaign-specific rules | [보도자료](https://www.shinhancard.com/pconts/company/html/promotion/press/1224226_3999.html) |
| Shinhan SOL페이 / 신한플레이 | 앱푸시 안내 페이지 | https://www.shinhancard.com/pconts/html/life/reliefService/MOBFM537/MOBFM537R01.html | `신한 SOL페이 > 혜택/이벤트` (inferred) | attendance/event notifications | app | discovery-only | notification and member-state dependency | [안내](https://www.shinhancard.com/pconts/html/life/reliefService/MOBFM537/MOBFM537R01.html) |
| 하나머니 | 트래블 미션 | https://m.hanacard.co.kr/MKTRVSTMPEVTM.web | `하나카드/하나머니 > 트래블 미션` | quiz and mission reward | mobile web + app | web-playwright | login, spend-linked missions | [트래블 미션](https://m.hanacard.co.kr/MKTRVSTMPEVTM.web) |
| 하나머니 | 하나카드 공지 | https://www.hanacard.co.kr/OPP35150001D.web?schID=ncd&mID=OPP35150001D&AN_NO=14234 | `하나머니 앱` (inferred) | service existence, app path evidence | web + app | discovery-only | public detail limited | [공지](https://www.hanacard.co.kr/OPP35150001D.web?schID=ncd&mID=OPP35150001D&AN_NO=14234) |
| NH멤버스 | NH main | https://www.nhmembers.co.kr/nhmem/main/main.nh | `NH멤버스 앱 > 애드팟 / NH터치애드 / 미션팟` | ad-view, touch ad, missions | web + app | manual-only | ad anti-fraud, login, caps | [NH멤버스](https://www.nhmembers.co.kr/nhmem/main/main.nh) |
| NH멤버스 | NH 공지 더보기 | https://www.nhmembers.co.kr/nhmem/main/ajaxAnnounceMore.ajax | `NH멤버스 앱` (inferred) | supporting evidence for app features | web | discovery-only | supporting evidence only | [공지 목록](https://www.nhmembers.co.kr/nhmem/main/ajaxAnnounceMore.ajax) |
| 우리카드 | 우리카드 main | https://www.wooricard.com/ | `우리WON카드 앱 > 혜택/이벤트` (inferred) | event and campaign hub | web + app | discovery-only | public always-on apptech surface limited | [우리카드](https://www.wooricard.com/) |
| 우리카드 | 모바일 이벤트 목록 | https://m.wooricard.com/dcmw/yh2/bbn/bbn01/evntprg/M2BBN201S03.do | `우리WON카드 앱 > 혜택/서비스 > 이벤트` | event listing | mobile web + app | web-playwright | login, changing campaigns | [이벤트 목록](https://m.wooricard.com/dcmw/yh2/bbn/bbn01/evntprg/M2BBN201S03.do) |
| 우리카드 | API portal | https://apiportal.wooricard.com/api-services | `우리WON카드 > 포인트/꿀머니 관련 서비스` (inferred) | supporting service evidence | web | discovery-only | not a direct claim flow | [API 포털](https://apiportal.wooricard.com/api-services) |

## Membership, retail, and point-hub surfaces

| Brand | Surface | Official URL | App entry path | Reward type | Surface type | Automation feasibility | Manual gates / blockers | Evidence |
|---|---|---|---|---|---|---|---|---|
| L.POINT | L.POINT main | https://www.lpoint.com/ | `L.POINT 앱 > 혜택` (inferred) | point hub | web + app | discovery-only | login, rotating promotions | [L.POINT](https://www.lpoint.com/) |
| L.POINT | app benefit page | https://m.lpoint.com/app/benefit/LWBA400100.do | `L.POINT 앱 > 혜택 > 출석체크/만보걷기/룰렛` | benefit hub | app + mobile web | android-scrcpy_adb | login, feature drift | [혜택](https://m.lpoint.com/app/benefit/LWBA400100.do) |
| L.POINT | affiliate/app landing | https://www.lpoint.com/app/affiliate/LHAA300100.do | `L.POINT 앱` | app entry and partner hub | web + app | discovery-only | support page, not direct claim flow | [앱/제휴](https://www.lpoint.com/app/affiliate/LHAA300100.do) |
| OK캐쉬백 | OK캐쉬백 main | https://www.okcashbag.com/ | `앱 > 적립 / 이벤트&혜택` (inferred) | points, events, partner cashback | web + app | android-scrcpy_adb | login, dynamic cards | [OK캐쉬백](https://www.okcashbag.com/) |
| OK캐쉬백 | 이용안내 | https://www.okcashbag.com/utility/okcashbagInfo.do | `앱 > 적립 탭` (inferred) | service overview | web + app | discovery-only | overview page only | [이용안내](https://www.okcashbag.com/utility/okcashbagInfo.do) |
| OK캐쉬백 | 상품쿠폰 적립 | https://www.okcashbag.com/earn/product-coupon | `앱 > 적립` | coupon-code point accrual | web + app | web-playwright | coupon ownership, daily caps | [상품쿠폰 적립](https://www.okcashbag.com/earn/product-coupon) |
| OK캐쉬백 | 이벤트 예시 | https://www.okcashbag.com/life/event/eventContent.do?eventId=183323 | `앱 > 이벤트&혜택 > 도전룰렛` (inferred) | roulette/event reward | web + app | android-scrcpy_adb | event drift, login | [이벤트](https://www.okcashbag.com/life/event/eventContent.do?eventId=183323) |
| OK캐쉬백 | 쇼핑 적립몰 | https://ccwww.okcashbag.com/online/frugalShoppingMall/frugalShoppingMallList.do | `앱 > 적립 > 쇼핑` | shopping cashback | web | web-playwright | tracking, ad-block interference | [쇼핑몰](https://ccwww.okcashbag.com/online/frugalShoppingMall/frugalShoppingMallList.do) |
| CJ ONE | app guide | https://m.cjone.com/cjmmobile/guide/oneApp.do | `앱 혜택/이벤트 > 매일룰렛/오늘미션` (inferred) | app reward hub | app + mobile web | discovery-only | login, app-first | [앱가이드](https://m.cjone.com/cjmmobile/guide/oneApp.do) |
| CJ ONE | 오늘의 운세 | https://m.cjone.com/cjmmobile/benefit/todayfortuneIntro.do | `CJ ONE 앱/모바일 > 혜택 > 오늘의 운세` | attendance-like daily reward | mobile web + app | web-playwright | login, weekly reset | [오늘의 운세](https://m.cjone.com/cjmmobile/benefit/todayfortuneIntro.do) |
| CJ ONE | 스탬프 이벤트 목록 | https://www.cjone.com/cjmweb/event-coupon/stamp/list.do | `CJ ONE > 이벤트/쿠폰 > 스탬프` | stamp and event points | web + app | web-playwright | rotating campaigns | [스탬프](https://www.cjone.com/cjmweb/event-coupon/stamp/list.do) |
| CJ ONE | 스탬프 종료 목록 | https://www.cjone.com/cjmweb/event-coupon/stamp/finish.do | `CJ ONE > 이벤트/쿠폰` | historical evidence for recurring stamp events | web | discovery-only | archived campaigns | [종료 스탬프](https://www.cjone.com/cjmweb/event-coupon/stamp/finish.do) |
| 모니모 | monimo main | https://www.monimo.com/ | `혜택 > 오늘의 혜택/월별미션/젤리챌린지` (inferred) | jelly reward hub | web + app | manual-only | app-heavy, financial context | [monimo](https://www.monimo.com/) |
| 모니모 | 삼성카드 공지 | https://www.samsungcard.com/personal/customer-service/conditions/message/UHPPCC0417M0.jsp | `monimo 혜택/이벤트` (inferred) | supporting reward-service evidence | web | discovery-only | public detail sparse | [삼성카드 공지](https://www.samsungcard.com/personal/customer-service/conditions/message/UHPPCC0417M0.jsp) |
| 해피포인트 | 해피포인트 main | https://www.happypointcard.com/page/main | `앱 포인트쌓기/포인트 더 받기` (inferred) | point hub | web + app | discovery-only | login, rotating challenges | [해피포인트](https://www.happypointcard.com/page/main) |
| 해피포인트 | 앱 소개 | https://www.happypointcard.com/page/presentation/app.spc | `앱 > 출첵제빵소/티켓룰렛/오늘의운세` (inferred) | app reward surfaces | app | android-scrcpy_adb | feature changes, auth | [앱 소개](https://www.happypointcard.com/page/presentation/app.spc) |
| 해피포인트 | membership intro | https://www.secta9ine.co.kr/membership.html | `해피포인트 앱` | supporting membership/reward evidence | web | discovery-only | intro page only | [멤버십 소개](https://www.secta9ine.co.kr/membership.html) |
| PAYCO | PAYCO main | https://www.payco.com/ | `PAYCO 앱 > 쿠폰/이벤트/포인트` (inferred) | payment + point hub | web + app | discovery-only | login, dynamic campaigns | [PAYCO](https://www.payco.com/) |
| PAYCO | Partyplus guide | https://events.payco.com/partyplus/guide | `PAYCO 앱/이벤트` (inferred) | coupon event with extra point accrual | web + app | web-playwright | event windows, partner conditions | [가이드](https://events.payco.com/partyplus/guide) |
| H.Point | H.Point main | https://h-point.co.kr/ | `H.Point 앱 > 이벤트/혜택` (inferred) | point hub | web + app | discovery-only | public event detail limited | [H.Point](https://h-point.co.kr/) |
| H.Point | app intro | https://h-point.co.kr/introduce/app.nhd | `H.Point 앱` | app entry evidence | web + app | discovery-only | intro page only | [앱 소개](https://h-point.co.kr/introduce/app.nhd) |
| 신세계포인트 | iOS app listing | https://apps.apple.com/kr/app/%EC%8B%A0%EC%84%B8%EA%B3%84%ED%8F%AC%EC%9D%B8%ED%8A%B8/id1580696737 | `신세계포인트 앱` | app-centric point hub | app | discovery-only | public web detail sparse | [앱스토어](https://apps.apple.com/kr/app/%EC%8B%A0%EC%84%B8%EA%B3%84%ED%8F%AC%EC%9D%B8%ED%8A%B8/id1580696737) |
| 신세계포인트/SSGPAY | SSGPAY card site | https://card.ssgpay.com/ | `SSGPAY/신세계포인트 연동` (inferred) | partner point ecosystem evidence | web + app | discovery-only | spend-linked, ecosystem-linked | [SSGPAY](https://card.ssgpay.com/) |

## Notes for connector backlog

- Highest-confidence v1 automation candidates from official signals: `Naver Pay official web`, `KB Pay attendance/quiz surfaces`, `Shinhan discover mission surfaces`, `OK캐쉬백 event and coupon flows`, `CJ ONE web attendance-like flows`.
- Immediate `manual-only` or `unsupported` zones in v1: sensor-heavy `Toss 만보기`, `모니모 걷기/health-permission flows`, any surface that introduces `CAPTCHA`, `OTP`, `biometric`, `location`, `pedometer`, or unexpected anti-fraud checks.
- App-only paths need an operator-owned session and approved-pattern promotion before auto-run.
