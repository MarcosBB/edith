// Grava a fala com uma voz da Siri, uma frase por linha da entrada padrão.
// Uso: swift siri.swift <voz> <arquivo.caf> <silêncio inicial> <silêncio entre frases> < frases
// O `say` aceita o nome dessas vozes, mas toca a voz padrão do Mac. Só a API de fala usa a voz certa,
// e só em programas assinados pela Apple: por isso este arquivo roda pelo `swift`, sem compilar antes.
import AVFoundation

final class Recorder: NSObject, AVSpeechSynthesizerDelegate {
    let url: URL, voice: AVSpeechSynthesisVoice, lead: Double, pause: Double
    let synthesizer = AVSpeechSynthesizer()
    var sentences: [String]
    var file: AVAudioFile?

    init(_ url: URL, _ voice: AVSpeechSynthesisVoice, _ sentences: [String], lead: Double, pause: Double) {
        (self.url, self.voice, self.sentences, self.lead, self.pause) = (url, voice, sentences, lead, pause)
        super.init()
        synthesizer.delegate = self
    }

    func next() {
        guard !sentences.isEmpty else {
            let recorded = file != nil
            file = nil  // fecha o arquivo antes de sair
            exit(recorded ? 0 : 1)
        }
        let utterance = AVSpeechUtterance(string: sentences.removeFirst())
        utterance.voice = voice
        synthesizer.write(utterance) { self.add($0) }
    }

    /// As vozes da Siri leem os comandos [[slnc]] em voz alta, então o silêncio é gravado aqui.
    func addSilence(_ seconds: Double) throws {
        guard let file, let silence = AVAudioPCMBuffer(
            pcmFormat: file.processingFormat,
            frameCapacity: AVAudioFrameCount(seconds * file.processingFormat.sampleRate)) else { return }
        silence.frameLength = silence.frameCapacity
        for part in UnsafeMutableAudioBufferListPointer(silence.mutableAudioBufferList) {
            memset(part.mData, 0, Int(part.mDataByteSize))
        }
        try file.write(from: silence)
    }

    func add(_ buffer: AVAudioBuffer) {
        guard let pcm = buffer as? AVAudioPCMBuffer, pcm.frameLength > 0 else { return }
        do {
            if file == nil {
                file = try AVAudioFile(
                    forWriting: url, settings: pcm.format.settings,
                    commonFormat: pcm.format.commonFormat, interleaved: pcm.format.isInterleaved)
                try addSilence(lead)
            }
            try file?.write(from: pcm)
        } catch { fail("não consegui gravar: \(error)") }
    }

    func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer, didFinish utterance: AVSpeechUtterance) {
        do {
            if !sentences.isEmpty { try addSilence(pause) }
        } catch { fail("não consegui gravar: \(error)") }
        next()
    }
}

func fail(_ message: String) -> Never {
    FileHandle.standardError.write((message + "\n").data(using: .utf8)!)
    exit(1)
}

let arguments = CommandLine.arguments
guard arguments.count == 5, let lead = Double(arguments[3]), let pause = Double(arguments[4]) else {
    fail("uso: swift siri.swift <voz> <arquivo.caf> <silêncio inicial> <silêncio entre frases>")
}
guard let voice = AVSpeechSynthesisVoice(identifier: arguments[1]) else { fail("voz não instalada: \(arguments[1])") }
let input = String(decoding: FileHandle.standardInput.readDataToEndOfFile(), as: UTF8.self)
let sentences = input.split(separator: "\n").map(String.init)
let recorder = Recorder(URL(fileURLWithPath: arguments[2]), voice, sentences, lead: lead, pause: pause)
recorder.next()
RunLoop.main.run()
