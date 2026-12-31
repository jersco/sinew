import AVFoundation
import UIKit
import UniformTypeIdentifiers

// The app's Blood, in work.blood, and how a thread of ours enters it.
@_silgen_name("blood_ios_aside") private func bloodAside(_ ticket: UInt64) -> Bool
@_silgen_name("blood_thread_enter") private func bloodThreadEnter() -> Int32
@_silgen_name("blood_thread_leave") private func bloodThreadLeave()

final class MacPlugin: Plugin, MacCalls, UIDocumentPickerDelegate {
    private var chosen: CheckedContinuation<URL, Error>?

    func here() async throws -> MacEvent {
        // Ticket 0 is nobody's: it asks whether a thread is let in, which no development build does.
        .here(threads: bloodAside(0))
    }

    func run(ticket: Int) async throws -> MacEvent {
        await withCheckedContinuation { done in
            // A thread, not a queue: a queue's threads have half a megabyte of stack.
            let thread = Thread {
                if bloodThreadEnter() == 0 { _ = bloodAside(UInt64(bitPattern: Int64(ticket))); bloodThreadLeave() }
                done.resume()
            }
            thread.stackSize = 16 << 20
            thread.qualityOfService = .userInitiated
            thread.start()
        }
        return .ran(ticket)
    }

    func save(path: String) async throws -> MacEvent {
        let file = BloodFiles.url(path)
        guard FileManager.default.fileExists(atPath: file.path) else { throw Failure(.missing, "There is no file to save.") }
        return .saved(try await choose(UIDocumentPickerViewController(forExporting: [file], asCopy: true)).lastPathComponent)
    }

    func folder(to: String) async throws -> MacEvent {
        let from = try await choose(UIDocumentPickerViewController(forOpeningContentTypes: [.folder])), place = BloodFiles.url(to)
        return try await Task.detached {
            let open = from.startAccessingSecurityScopedResource()
            defer { if open { from.stopAccessingSecurityScopedResource() } }
            let files = FileManager.default
            try? files.removeItem(at: place)
            try files.createDirectory(at: place, withIntermediateDirectories: true)
            var room = 2_000_000_000
            for case let file as URL in files.enumerator(at: from, includingPropertiesForKeys: [.fileSizeKey, .isRegularFileKey], options: [.skipsHiddenFiles]) ?? .init() {
                guard ["json", "wav", "ogg"].contains(file.pathExtension.lowercased()) else { continue }
                let about = try file.resourceValues(forKeys: [.fileSizeKey, .isRegularFileKey])
                guard about.isRegularFile == true else { continue }
                room -= about.fileSize ?? 0
                guard room > 0 else { throw Failure(.failed, "That folder is too large to be a sounds pack.") }
                let copy = place.appending(path: file.lastPathComponent)
                if !files.fileExists(atPath: copy.path) { try files.copyItem(at: file, to: copy) }
            }
            return .folder(name: from.lastPathComponent)
        }.value
    }

    func decode(path: String, to: String) async throws -> MacEvent {
        let from = BloodFiles.url(path), place = BloodFiles.url(to)
        return try await Task.detached {
            guard let sound = try? AVAudioFile(forReading: from), sound.length > 0,
                  let buffer = AVAudioPCMBuffer(pcmFormat: sound.processingFormat, frameCapacity: AVAudioFrameCount(min(sound.length, 48_000 * 600)))
            else { throw Failure(.failed, "That file could not be read as a sound.") }
            try sound.read(into: buffer, frameCount: buffer.frameCapacity)
            try? FileManager.default.removeItem(at: place)
            let form = sound.processingFormat
            let wav = try AVAudioFile(forWriting: place, settings: [
                AVFormatIDKey: kAudioFormatLinearPCM, AVSampleRateKey: form.sampleRate, AVNumberOfChannelsKey: form.channelCount,
                AVLinearPCMBitDepthKey: 32, AVLinearPCMIsFloatKey: true, AVLinearPCMIsBigEndianKey: false,
            ], commonFormat: form.commonFormat, interleaved: form.isInterleaved)
            try wav.write(from: buffer)
            return .decoded(to)
        }.value
    }

    private func choose(_ picker: UIDocumentPickerViewController) async throws -> URL {
        guard let screen else { throw Failure(.unavailable, "The app is not on screen.") }
        picker.delegate = self
        chosen?.resume(throwing: Failure(.cancelled, "Nothing was chosen."))
        return try await withCheckedThrowingContinuation {
            chosen = $0
            screen.present(picker, animated: true)
        }
    }
    func documentPicker(_ picker: UIDocumentPickerViewController, didPickDocumentsAt urls: [URL]) {
        if let url = urls.first { chosen?.resume(returning: url) } else { chosen?.resume(throwing: Failure(.cancelled, "Nothing was chosen.")) }
        chosen = nil
    }
    func documentPickerWasCancelled(_ picker: UIDocumentPickerViewController) {
        chosen?.resume(throwing: Failure(.cancelled, "Nothing was chosen."))
        chosen = nil
    }
}
