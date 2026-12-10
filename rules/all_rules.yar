/*
 * LAB FINGERPRINT RULES, not general malware/functionality detection.
 * Conditions intentionally retained from the original archive.
 * Scan extracted application .pyc with a compatible YARA CLI in the VM.
 * Sample-level: a label matches if at least one relevant application .pyc matches.
 * Avoid treating bundled dependencies as application behavior evidence.
 * Names/banners remain intentional limitations; test renamed variants separately.
 * PyInstaller_Packer_Generic is informational only, excluded from P/R/F1.
 * No scan result is supplied or claimed for this revised source version.
 */

rule Downloader_Simulated
{
    meta:
        description = "Fingerprint of the laboratory Downloader sample"
        scope = "laboratory_fingerprint_not_general_detection"
        type = "Downloader"
    strings:
        $lib = "requests" ascii
        $url_ip = /https?:\/\/[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}/ ascii
        $out_name = "downloaded_file" ascii
    condition:
        $lib and ($url_ip or $out_name)
}

rule Dropper_Simulated
{
    meta:
        description = "Fingerprint of the laboratory Dropper sample"
        scope = "laboratory_fingerprint_not_general_detection"
        type = "Dropper"
    strings:
        $b64 = "b64decode" ascii
        $startfile = "startfile" ascii
        $out_name = "dropped_payload" ascii
    condition:
        $out_name and ($b64 or $startfile)
}

rule Keylogger_Demo_Pynput
{
    meta:
        description = "Fingerprint of the consent-based laboratory Keylogger"
        scope = "laboratory_fingerprint_not_general_detection"
        type = "Keylogger"
    strings:
        $out = "keylog_demo.txt" ascii
        $lib = "pynput" ascii
        $cb = "on_press" ascii
        $cls = "Listener" ascii
    condition:
        $out and $lib and ($cb or $cls)
}

rule C2_Demo_Socket
{
    meta:
        description = "Fingerprint of the loopback C2 laboratory client"
        scope = "laboratory_fingerprint_not_general_detection"
        type = "Command_and_Control"
    strings:
        $beacon = "BEACON" ascii
        $agent = "DEMO-AGENT-01" ascii
        $net = "AF_INET" ascii
        $pong = "PONG" ascii
    condition:
        $net and $beacon and ($agent or $pong)
}

rule PowerShell_Exec_Demo
{
    meta:
        description = "Fingerprint of the fixed-script PowerShell laboratory sample"
        scope = "laboratory_fingerprint_not_general_detection"
        type = "PowerShell_Execution"
    strings:
        $ps = "powershell" ascii nocase
        $enc = "-EncodedCommand" ascii
        $np = "-NoProfile" ascii
        $mark = "PowerShell execution - do an PTMD" ascii
    condition:
        $ps and ($enc or $np) and $mark
}

rule PyInstaller_Packer_Generic
{
    meta:
        description = "Informational packer strings; not a functionality label"
        scope = "informational_only_exclude_from_functionality_metrics"
        type = "Generic_Packer"
    strings:
        $err = "Failed to extract %s: failed to open archive file!"
        $pyz = "PYZ-00.pyz"
    condition:
        any of them
}
