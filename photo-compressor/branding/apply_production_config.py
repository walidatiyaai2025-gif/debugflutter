#!/usr/bin/env python3
"""Idempotently apply the user-confirmed PixNilo Android/Firebase/AdMob configuration.

Run AFTER Flutter scaffolding and PixNilo branding; never embeds private FCM service accounts.
"""
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
mobile = root / 'mobile'
android = mobile / 'android'
app = android / 'app'
google_source = root / 'firebase' / 'google-services.json'
assert google_source.exists(), 'Missing official Firebase Android client config'
project = json.loads(google_source.read_text(encoding='utf-8'))
assert project['project_info']['project_id'] == 'pixnilo-production'
assert len(project['client']) == 1
assert project['client'][0]['client_info']['android_client_info']['package_name'] == 'com.fiftysols.pixnilo'
app.joinpath('google-services.json').write_text(json.dumps(project, indent=2) + '\n', encoding='utf-8')


def patch(filename, old, new, required=True):
    path = root / filename
    s = path.read_text(encoding='utf-8')
    if new and new in s:
        return
    if old in s:
        path.write_text(s.replace(old, new), encoding='utf-8')
    elif required:
        raise AssertionError(f'Expected source text is missing: {filename}: {old[:80]}')


patch('mobile/pubspec.yaml', 'version: 0.2.0+2', 'version: 1.0.0+3', required=False)
patch('mobile/android/gradle/wrapper/gradle-wrapper.properties', 'gradle-8.13-all.zip', 'gradle-8.14-all.zip', required=False)
patch('mobile/android/settings.gradle.kts', 'version "2.2.0"', 'version "2.2.20"', required=False)
patch('mobile/android/settings.gradle.kts', '    id("org.jetbrains.kotlin.android") version "2.2.20" apply false', '    id("org.jetbrains.kotlin.android") version "2.2.20" apply false\n    id("com.google.gms.google-services") version "4.6.0" apply false')
patch('mobile/android/app/build.gradle.kts', '    id("dev.flutter.flutter-gradle-plugin")', '    id("dev.flutter.flutter-gradle-plugin")\n    id("com.google.gms.google-services")')
patch('mobile/android/app/build.gradle.kts', 'com.fiftysols.photocompressor', 'com.fiftysols.pixnilo')
patch('mobile/android/app/build.gradle.kts', '    kotlinOptions { jvmTarget = "17" }\n', '', required=False)
patch('mobile/android/app/build.gradle.kts', '''        manifestPlaceholders["adMobAppId"] = (
            project.findProperty("ADMOB_APP_ID") ?: "ca-app-pub-3940256099942544~3347511713"
        ).toString()''', '''        manifestPlaceholders["adMobAppId"] = "ca-app-pub-3940256099942544~3347511713"''')
patch('mobile/android/app/build.gradle.kts', '    buildTypes {\n', '''    buildTypes {
        getByName("debug") {
            // Test SDK App ID is mandatory for every installable debug build.
            manifestPlaceholders["adMobAppId"] = "ca-app-pub-3940256099942544~3347511713"
        }
''')
patch('mobile/android/app/build.gradle.kts', '''        getByName("release") {
            // No silent debug-key signing. Supply upload-key settings for store release.
            isMinifyEnabled = false''', '''        getByName("release") {
            // Production App ID only in a signed release; keep debug on test inventory.
            manifestPlaceholders["adMobAppId"] = "ca-app-pub-3218037275900725~4751750211"
            isMinifyEnabled = false
            isShrinkResources = false''')
build_gradle = app / 'build.gradle.kts'
s = build_gradle.read_text(encoding='utf-8')
if 'kotlin {\n    compilerOptions' not in s:
    s += '\nkotlin {\n    compilerOptions {\n        jvmTarget.set(org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17)\n    }\n}\n'
    build_gradle.write_text(s, encoding='utf-8')
# Previous CI build fixes may already add this flag; keep one copy only.
s = build_gradle.read_text(encoding='utf-8')
s = s.replace('            isShrinkResources = false\n            isShrinkResources = false', '            isShrinkResources = false')
build_gradle.write_text(s, encoding='utf-8')

for old in [app / 'src/main/kotlin/com/fiftysols/photocompressor/MainActivity.kt',
            app / 'src/main/kotlin/com/fiftysols/photo_compressor/MainActivity.kt']:
    if old.exists(): old.unlink()
activity = app / 'src/main/kotlin/com/fiftysols/pixnilo/MainActivity.kt'
activity.parent.mkdir(parents=True, exist_ok=True)
activity.write_text('package com.fiftysols.pixnilo\n\nimport io.flutter.embedding.android.FlutterActivity\n\nclass MainActivity : FlutterActivity()\n', encoding='utf-8')


# No automatic FCM token or Analytics collection until the user opts in.
manifest = app / 'src/main/AndroidManifest.xml'
manifest_xml = manifest.read_text(encoding='utf-8')
if 'firebase_messaging_auto_init_enabled' not in manifest_xml:
    needle = '        <meta-data android:name="flutterEmbedding" android:value="2"/>'
    assert needle in manifest_xml, 'AndroidManifest insertion anchor not found'
    tags = ('        <meta-data android:name="firebase_messaging_auto_init_enabled" android:value="false"/>\n'
            '        <meta-data android:name="firebase_analytics_collection_enabled" android:value="false"/>\n')
    manifest_xml = manifest_xml.replace(needle, tags + needle)
    manifest.write_text(manifest_xml, encoding='utf-8')

# Preserve offline-first app and existing four steps; add native Firebase initialization.
patch('mobile/lib/main.dart', "import 'package:firebase_messaging/firebase_messaging.dart';", "import 'package:firebase_messaging/firebase_messaging.dart';\nimport 'package:firebase_core/firebase_core.dart';")
patch('mobile/lib/main.dart', '''void main() {
  WidgetsFlutterBinding.ensureInitialized();''', '''Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  // Native google-services.json is the canonical Firebase Android config.
  // Remote push registration only starts after explicit user opt-in.
  try {
    await Firebase.initializeApp();
    FirebaseMessaging.onBackgroundMessage(messagingBackgroundHandler);
  } catch (error) {
    debugPrint('Firebase initialization unavailable: $error');
  }''')

patch('mobile/lib/main.dart', "const Text('PixNilo v0.2.0 · 50SOLS')", "const Text('PixNilo v1.0.0 · 50SOLS')", required=False)

notes = mobile / 'lib/notifications.dart'
s = notes.read_text(encoding='utf-8')
s = re.sub(r"const firebaseAppId = String.fromEnvironment\('FIREBASE_APP_ID'\);.*?const firebaseProject = String.fromEnvironment\('FIREBASE_PROJECT_ID'\);\n", '', s, flags=re.S)
s = re.sub(r"@pragma\('vm:entry-point'\)\nFuture<void> messagingBackgroundHandler\(RemoteMessage message\) async \{.*?\n\}", "@pragma('vm:entry-point')\nFuture<void> messagingBackgroundHandler(RemoteMessage message) async {\n  await Firebase.initializeApp();\n}", s, flags=re.S)
s = re.sub(r'  static bool get configured => firebaseAppId.isNotEmpty &&\n    firebaseApiKey.isNotEmpty && firebaseSender.isNotEmpty &&\n    firebaseProject.isNotEmpty && BackendApi.configured;', '  static bool get configured => Firebase.apps.isNotEmpty && BackendApi.configured;', s)
s = re.sub(r'        await Firebase.initializeApp\(options: const FirebaseOptions\(\n          apiKey: firebaseApiKey, appId: firebaseAppId,\n          messagingSenderId: firebaseSender, projectId: firebaseProject,\n        \)\);\n', '', s)
s = s.replace('        FirebaseMessaging.onBackgroundMessage(messagingBackgroundHandler);\n', '')
notes.write_text(s, encoding='utf-8')

backend_dart = mobile / 'lib/backend.dart'
s = backend_dart.read_text(encoding='utf-8')
s = s.replace("import 'package:flutter/foundation.dart';\n", '')
if 'const pixniloBannerId' not in s:
    s = s.replace("const useProductionAds = bool.fromEnvironment('USE_PRODUCTION_ADS', defaultValue: false);", "const useProductionAds = bool.fromEnvironment('USE_PRODUCTION_ADS', defaultValue: false);\nconst pixniloBannerId = 'ca-app-pub-3218037275900725/7804901920';\nconst pixniloInterstitialId = 'ca-app-pub-3218037275900725/3438668540';")
s = s.replace('this.pages = const {}, this.privacyUrl = \'\'','this.pages = const {}, this.privacyUrl = \'\', this.interstitialUnit = \'\'')
s = s.replace('  final String bannerUnit;\n', '  final String bannerUnit;\n  final String interstitialUnit;\n')
s = s.replace("      bannerUnit: ads['android_banner_unit'] is String ? ads['android_banner_unit'] as String : '',", "      bannerUnit: ads['android_banner_unit'] is String ? ads['android_banner_unit'] as String : pixniloBannerId,\n      interstitialUnit: ads['android_interstitial_unit'] is String ? ads['android_interstitial_unit'] as String : pixniloInterstitialId,")
s = s.replace("if (!configured) return RemoteConfig(adsEnabled: !kReleaseMode);", "if (!configured) return const RemoteConfig(adsEnabled: true, bannerUnit: pixniloBannerId, interstitialUnit: pixniloInterstitialId);")
s = s.replace("return RemoteConfig(adsEnabled: !kReleaseMode);", "return const RemoteConfig(adsEnabled: false); // Fail closed when a configured backend is unavailable.")
backend_dart.write_text(s, encoding='utf-8')

ads_dart = mobile / 'lib/ads.dart'
s = ads_dart.read_text(encoding='utf-8')
if 'String bannerUnitFor(' not in s:
    s = s.replace("const sampleBannerId = 'ca-app-pub-3940256099942544/6300978111';", "const sampleBannerId = 'ca-app-pub-3940256099942544/6300978111';\n\n// The interstitial ID is reserved for a future opt-in placement policy.\n// This release does not load or show interstitial ads.\nString bannerUnitFor({required bool isRelease, required bool enableProduction, String? remote}) {\n  if (!isRelease || !enableProduction) return sampleBannerId;\n  final candidate = (remote ?? '').trim();\n  return RegExp(r'^ca-app-pub-[0-9]{16}/[0-9]{10}$').hasMatch(candidate)\n    ? candidate : pixniloBannerId;\n}\n")
s = s.replace("    final productionUnit = widget.config.bannerUnit;\n    final id = kReleaseMode && useProductionAds &&\n      RegExp(r'^ca-app-pub-[0-9]{16}/[0-9]{10}$').hasMatch(productionUnit)\n      ? productionUnit : sampleBannerId;", "    final id = bannerUnitFor(isRelease: kReleaseMode,\n      enableProduction: useProductionAds, remote: widget.config.bannerUnit);")
ads_dart.write_text(s, encoding='utf-8')

# Backend settings honor admin choice, default to the units supplied by owner.
patch('backend/src/schema.php', "'ads_enabled' => '0', 'android_banner_unit' => '',", "'ads_enabled' => '1', 'android_banner_unit' => 'ca-app-pub-3218037275900725/7804901920',\n      'android_interstitial_unit' => 'ca-app-pub-3218037275900725/3438668540', 'interstitial_enabled' => '0',", required=False) if (root / 'backend/src/schema.php').exists() else None
if (root / 'backend/public/index.php').exists():
    patch('backend/public/index.php', "'android_banner_unit'=>$settings['android_banner_unit'] ?? '',", "'android_banner_unit'=>$settings['android_banner_unit'] ?? 'ca-app-pub-3218037275900725/7804901920',\n        'android_interstitial_unit'=>$settings['android_interstitial_unit'] ?? 'ca-app-pub-3218037275900725/3438668540',\n        'interstitial_enabled'=>false, // Reserved; no interstitial placement in app.")
    patch('backend/public/index.php', "<title>Photo Compressor Privacy Policy</title>", "<title>PixNilo Privacy Policy</title>", required=False)
    patch('backend/public/index.php', "— Photo Compressor</h1>", "— PixNilo</h1>", required=False)
if (root / 'backend/public/admin.php').exists():
    patch('backend/public/admin.php', "<p class=\"muted\">Debug and non-production builds ALWAYS use Google test ads.", "<p class=\"muted\">Production Banner: ca-app-pub-3218037275900725/7804901920. Reserved Interstitial (disabled): ca-app-pub-3218037275900725/3438668540. Debug and non-production builds ALWAYS use Google test ads.")
if (root / 'backend/tests/integration.php').exists():
    patch('backend/tests/integration.php', "($installed['ads_enabled']??'?')!=='0'", "($installed['ads_enabled']??'?')!=='1'")

# The same Firebase config is used by Android and CI; never include server credentials.
assert 'com.fiftysols.pixnilo' in (app / 'build.gradle.kts').read_text()
assert 'com.google.gms.google-services' in (app / 'build.gradle.kts').read_text()
assert 'ca-app-pub-3218037275900725~4751750211' in (app / 'build.gradle.kts').read_text()
assert 'ca-app-pub-3218037275900725/7804901920' in backend_dart.read_text()
tests = mobile / 'test/production_settings_test.dart'
if not tests.exists():
    tests.write_text("""import 'package:flutter_test/flutter_test.dart';
import 'package:photo_compressor/ads.dart';
import 'package:photo_compressor/backend.dart';

void main() {
  test('Debug builds never select live AdMob banner inventory', () {
    expect(bannerUnitFor(isRelease: false, enableProduction: true,
      remote: pixniloBannerId), sampleBannerId);
  });
  test('A release opt-in uses owner Banner ID', () {
    expect(bannerUnitFor(isRelease: true, enableProduction: true, remote: ''), pixniloBannerId);
    expect(bannerUnitFor(isRelease: true, enableProduction: false,
      remote: pixniloBannerId), sampleBannerId);
  });
  test('Backend can disable banners', () {
    final cfg = RemoteConfig.fromJson({'ads': {'enabled': false,
      'android_banner_unit': pixniloBannerId}});
    expect(cfg.adsEnabled, isFalse);
    expect(cfg.bannerUnit, pixniloBannerId);
  });
}
""", encoding='utf-8')
print('PixNilo production client settings applied safely. Service account not included.')