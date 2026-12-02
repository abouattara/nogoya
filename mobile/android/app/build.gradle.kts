import java.util.Properties

plugins {
    id("com.android.application")
    id("kotlin-android")
    // The Flutter Gradle Plugin must be applied after the Android and Kotlin Gradle plugins.
    id("dev.flutter.flutter-gradle-plugin")
}

// La clé d'envoi Play Store. Elle ne vit jamais dans le dépôt : le fichier
// `android/key.properties` (ignoré par git, modèle dans
// `key.properties.example`) dit où elle est et donne son mot de passe.
// Les variables d'environnement BINOGOYA_KEYSTORE_* passent devant, pour
// une machine de build qui ne doit rien écrire sur disque.
val uploadKey = Properties().apply {
    val file = rootProject.file("key.properties")
    if (file.exists()) file.inputStream().use { load(it) }
    mapOf(
        "storeFile" to "BINOGOYA_KEYSTORE_FILE",
        "storePassword" to "BINOGOYA_KEYSTORE_PASSWORD",
        "keyAlias" to "BINOGOYA_KEY_ALIAS",
        "keyPassword" to "BINOGOYA_KEY_PASSWORD",
    ).forEach { (key, env) -> System.getenv(env)?.let { setProperty(key, it) } }
}
val hasUploadKey = listOf("storeFile", "storePassword", "keyAlias")
    .all { !uploadKey.getProperty(it).isNullOrBlank() }

android {
    namespace = "com.binogoya.binogoya"
    compileSdk = flutter.compileSdkVersion
    ndkVersion = flutter.ndkVersion

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = JavaVersion.VERSION_17.toString()
    }

    defaultConfig {
        // TODO: Specify your own unique Application ID (https://developer.android.com/studio/build/application-id.html).
        applicationId = "com.binogoya.binogoya"
        // You can update the following values to match your application needs.
        // For more information, see: https://flutter.dev/to/review-gradle-config.
        minSdk = flutter.minSdkVersion
        targetSdk = flutter.targetSdkVersion
        versionCode = flutter.versionCode
        versionName = flutter.versionName
    }

    signingConfigs {
        if (hasUploadKey) {
            create("upload") {
                storeFile = file(uploadKey.getProperty("storeFile"))
                storePassword = uploadKey.getProperty("storePassword")
                keyAlias = uploadKey.getProperty("keyAlias")
                // Un magasin PKCS12, celui que crée keytool aujourd'hui, n'a
                // qu'un mot de passe : la clé reprend celui du magasin.
                keyPassword = uploadKey.getProperty("keyPassword")
                    ?.takeIf { it.isNotBlank() } ?: uploadKey.getProperty("storePassword")
            }
        }
    }

    buildTypes {
        release {
            // Sans clé d'envoi, la version release reste signée avec la clé
            // de débogage, pour l'essayer sur un téléphone ; le Play Store
            // refuse un tel fichier, il ne peut donc pas partir par erreur.
            signingConfig = if (hasUploadKey) {
                signingConfigs.getByName("upload")
            } else {
                logger.warn("BINOGOYA : pas de key.properties, release signée avec la clé de débogage.")
                signingConfigs.getByName("debug")
            }
        }
    }
}

flutter {
    source = "../.."
}
