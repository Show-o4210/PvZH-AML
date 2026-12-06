// SPDX-License-Identifier: GPL-3.0-or-later

pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}

require(gradle.gradleVersion == "9.5.0") {
    "PVZH-UABE uses Gradle 9.5.0 (found ${gradle.gradleVersion})."
}

rootProject.name = "PVZH-UABE"
include(":app")
