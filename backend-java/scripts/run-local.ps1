# Local launcher for QUANT AI Java 21 Spring Boot Gateway (8 GB RAM tuned)
$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectDir = Split-Path -Parent $ScriptDir
$JarPath = Join-Path $ProjectDir "target\quant-ai-gateway-0.1.0.jar"

if (-not (Test-Path $JarPath)) {
    throw "JAR not found at $JarPath. Build first with: .\mvnw.cmd clean package -DskipTests"
}

java -Xms128m -Xmx384m -jar $JarPath
